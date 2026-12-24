import random
import asyncio
import httpx
from collections import OrderedDict
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any, Optional
import time

from bitcoin_mcp.config import Config

class APIError(Exception):
    """An upstream API call failed. The message is safe to show to the model."""


def retry_after_seconds(response: httpx.Response) -> Optional[float]:
    """Seconds asked by a Retry-After header (delay or HTTP date), or None without a usable one."""
    value = response.headers.get("retry-after")
    if not isinstance(value, str) or not value.strip():
        return None
    value = value.strip()
    if value.isdigit():
        return float(value)
    try:
        return max(0.0, (parsedate_to_datetime(value) - datetime.now(timezone.utc)).total_seconds())
    except (TypeError, ValueError):
        return None


class TTLCache:
    """Bounded cache: entries expire after `ttl` seconds, and beyond `max_entries`
    the least recently used one is dropped, so memory stays bounded whatever the inputs."""

    def __init__(self, ttl: float, max_entries: int):
        self.ttl: float = ttl
        self.max_entries: int = max_entries
        self._entries: OrderedDict[str, tuple[float, Any]] = OrderedDict()  # key -> (expires_at, value)

    def get(self, key: str) -> Any:
        entry = self._entries.get(key)
        if entry is None:
            return None
        expires_at, value = entry
        if time.monotonic() >= expires_at:
            del self._entries[key]
            return None
        self._entries.move_to_end(key)
        return value

    def set(self, key: str, value: Any) -> None:
        self._entries[key] = (time.monotonic() + self.ttl, value)
        self._entries.move_to_end(key)
        while len(self._entries) > self.max_entries:
            self._entries.popitem(last=False)

    def clear(self) -> None:
        self._entries.clear()

    def __len__(self) -> int:
        return len(self._entries)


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
        self.max_retry: int = Config.MAX_RETRIES

        self.enable_retry: bool = Config.ENABLE_RETRY
        self.enable_cache: bool = Config.ENABLE_CACHE

        self._cache: TTLCache = TTLCache(ttl=Config.CACHE_TTL_TIME, max_entries=Config.CACHE_MAX_ENTRIES)

        self.client = httpx.AsyncClient(timeout=self.timeout)

    async def close(self):
        """Close the underlying HTTP client."""
        await self.client.aclose()

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()

    async def get(self, endpoint: str) -> Any:
        """GET with TTL cache. Raises APIError when the call fails."""
        url = f"{self.base_url}{endpoint}"

        cached = self._cache.get(url) if self.enable_cache else None
        if cached is not None:
            return cached

        for attempts in range(self.max_retry + 1):
            wait: Optional[float] = None  # set when the API says how long to wait
            try:
                response = await self.client.get(url)
                response.raise_for_status()

                try:
                    data = response.json()
                except ValueError:
                    data = response.text

                if self.enable_cache:
                    self._cache.set(url, data)
                return data

            except httpx.HTTPStatusError as e:
                status = e.response.status_code
                body = str(e.response.text).strip()[:200]
                if body.startswith("<"):  # HTML error page: noise for the model
                    body = ""
                error = f"{url} returned HTTP {status}" + (f": {body}" if body else "")
                retryable = 500 <= status < 600
                if status == 429:  # rate limited: wait as asked, unless it is too long for a tool call
                    wait = retry_after_seconds(e.response)
                    if wait is not None and wait > Config.RATE_LIMIT_MAX_WAIT:
                        raise APIError(f"{url} is rate limiting requests (HTTP 429), retry in {wait:.0f} s") from e
                    retryable = True
                    error = f"{url} is rate limiting requests (HTTP 429)"
            except (httpx.TimeoutException, httpx.NetworkError) as e:
                error = f"{url} unreachable ({type(e).__name__})"
                retryable = True

            if not self.enable_retry or not retryable or attempts >= self.max_retry:
                raise APIError(error)

            # Retry-After when given, else exponential backoff with full jitter
            sleep_time = wait if wait is not None else min(10, random.randint(0, 2**attempts))
            await asyncio.sleep(sleep_time)
