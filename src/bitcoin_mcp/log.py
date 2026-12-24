import logging
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path
from typing import Optional

from bitcoin_mcp.config import Config


# Docs : https://docs.python.org/3/library/logging.html
class LoggerMCP:
    """Server Logger Class"""

    def __init__(self):
        self.logger_name: str = Config.LOGGER_NAME
        self.log_dir: Path = Path(Config.LOG_DIR)
        self.level: str = Config.LOG_LEVEL
        self.backup_count: int = Config.LOGGER_BACKUP_COUNT
        self.console_output: bool = Config.LOGGER_CONSOLE_OUTPUT

        self.root_logger: logging.Logger = logging.getLogger()

        self._setup_logger()

    def _setup_logger(self) -> None:
        """Setup the Logger"""
        log_level = getattr(logging, self.level.upper(), logging.INFO)

        self.root_logger.setLevel(log_level)

        for handler in self.root_logger.handlers[:]:
            handler.close()
            self.root_logger.removeHandler(handler)

        formatter = logging.Formatter(
            fmt="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        try:
            self.log_dir.mkdir(parents=True, exist_ok=True)
            file_handler = TimedRotatingFileHandler(
                filename=self.log_dir / "server.log",
                when="midnight",
                interval=1,
                backupCount=self.backup_count,
                encoding="utf-8",
                utc=True,
            )
        except OSError as e:
            # A read-only home or container must not stop the server: keep console logs only.
            file_handler = None
            log_dir_error = e

        if file_handler is not None:
            file_handler.setLevel(log_level)
            file_handler.setFormatter(formatter)
            self.root_logger.addHandler(file_handler)

        if self.console_output:
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.INFO)  # Less verbose in console
            console_formatter = logging.Formatter(
                fmt="%(asctime)s | %(name)s | %(levelname)s | %(message)s"
            )
            console_handler.setFormatter(console_formatter)
            self.root_logger.addHandler(console_handler)

        if file_handler is None:
            self.root_logger.warning(f"File logging disabled, cannot write to {self.log_dir}: {log_dir_error}")



# Singleton instance for the logger
_mcp_logger: Optional[LoggerMCP] = None

def get_logger() -> LoggerMCP:
    """Get or Create & Setup Logger Instance"""
    global _mcp_logger
    if _mcp_logger is None:
        _mcp_logger = LoggerMCP()
    return _mcp_logger
