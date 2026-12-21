import os
from dataclasses import dataclass
from pathlib import Path

@dataclass
class Config:
    # API URLs
    MEMPOOL_API_URL: str = "https://mempool.space/api"
    COINGECKO_API_URL: str = "https://api.coingecko.com/api/v3"
    BLOCKCHAIN_INFO_API_URL: str = "https://blockchain.info"
    ALTERNATIVE_API_URL: str = "https://api.alternative.me"

    SATOSHI: int = 100_000_000

    # Retry & Cache
    ENABLE_CACHE: bool = True
    ENABLE_RETRY: bool = True

    # APIs Management
    CACHE_TTL_TIME: int = 60
    CACHE_MAX_ENTRIES: int = 128  # per API client
    MAX_RETRIES: int = 3
    RATE_LIMIT_MAX_WAIT: int = 10  # seconds; a longer Retry-After fails fast instead of waiting

    # Timeout
    API_CONNECT_TIMEOUT: int = 5
    API_READ_TIMEOUT: int = 30
    API_WRITE_TIMEOUT: int = 10
    API_POOL_TIMEOUT: int = 5

    # Logging
    LOGGER_NAME: str = "bitcoin_mcp_server"
    # Outside the package, so logs never land in site-packages. Override with BITCOIN_MCP_LOG_DIR.
    LOG_DIR: str = os.environ.get("BITCOIN_MCP_LOG_DIR") or str(Path.home() / ".bitcoin_mcp" / "logs")
    LOG_LEVEL: str = "INFO"
    LOGGER_BACKUP_COUNT: int = 30
    LOGGER_CONSOLE_OUTPUT: bool = True


config = Config()