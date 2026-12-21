import random
import asyncio
import httpx
from typing import Dict, Any
import time

from bitcoin_mcp.config import Config

class APIError(Exception):
    """An upstream API call failed. The message is safe to show to the model."""


# docs = https://www.python-httpx.org/
class APIClient:
    """Basic async HTTP Client"""

    def __init__(self, base_url: str):
        self.base_url: str = base_url

        self.timeout: httpx.Timeout = httpx.Timeout(
            connect= Config.API_CONNECT_TIMEOUT,
            read=Config.API_READ_TIMEOUT,
            write=Config.API_WRITE_TIMEOUT,
            pool=Config.API_POOL_TIMEOUT
        )
        self.ttl: int = Config.CACHE_TTL_TIME
        self.max_retry: int = Config.MAX_RETRIES

        self.enable_retry: bool = Config.ENABLE_RETRY
        self.enable_cache: bool = Config.ENABLE_CACHE

        self._cache: Dict[str, tuple] = {}

        self.client = httpx.AsyncClient(timeout=self.timeout)

    async def close(self):
        """Close the underlying HTTP client."""
        await self.client.aclose()

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()

    def _get_from_cache(self, key: str):
        if not self.enable_cache:
            return None

        entry = self._cache.get(key)
        if not entry:
            return None

        data, timestamp = entry
        if time.time() - timestamp < self.ttl:
            return data

        return None

    def _save_to_cache(self, key: str, data: Any):
        if self.enable_cache:
            self._cache[key] = (data, time.time())

    async def get(self, endpoint: str) -> Any:
        """GET with TTL cache. Raises APIError when the call fails."""
        url = f"{self.base_url}{endpoint}"

        cached = self._get_from_cache(url)
        if cached is not None:
            return cached

        for attempts in range(self.max_retry + 1):
            try:
                response = await self.client.get(url)
                response.raise_for_status()

                try:
                    data = response.json()
                except ValueError:
                    data = response.text

                self._save_to_cache(url, data)
                return data

            except httpx.HTTPStatusError as e:
                status = e.response.status_code
                body = str(e.response.text).strip()[:200]
                if body.startswith("<"):  # HTML error page: noise for the model
                    body = ""
                error = f"{url} returned HTTP {status}" + (f": {body}" if body else "")
                retryable = 500 <= status < 600
            except (httpx.TimeoutException, httpx.NetworkError) as e:
                error = f"{url} unreachable ({type(e).__name__})"
                retryable = True

            if not self.enable_retry or not retryable or attempts >= self.max_retry:
                raise APIError(error)

            sleep_time = min(10, random.randint(0, 2**attempts)) # Exponential Backoff with Full Jitter
            await asyncio.sleep(sleep_time)
