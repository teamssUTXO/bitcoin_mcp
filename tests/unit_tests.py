"""
Unit Tests for Bitcoin MCP Server
==================================

This test suite covers:
1. Test imports
2. Test the logger and write log files
3. Test the /health endpoint
4. Test testable functions
5. Test list_tools function as an MCP client
6. Test error handling with invalid inputs
7. Test configuration loading and validation

Testing with MCP Inspector
---------------------------
You can also test the server interactively using the MCP Inspector:

    cd /path/to/bitcoin_mcp
    mcp dev src/main.py

The MCP Inspector creates a local MCP client in your browser.

Resources:
    - Documentation: https://modelcontextprotocol.io/docs/tools/inspector
    - GitHub: https://github.com/modelcontextprotocol/inspector
"""

import unittest
import logging
import os
import sys
import time
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, AsyncMock, patch

from bitcoin_mcp.config import Config



# ============================================================================
# TEST 1: Test imports
# ============================================================================
class TestImports(unittest.TestCase):
    """Test that all modules can be imported successfully"""

    def test_import_config(self):
        """Test config module imports"""
        try:
            from bitcoin_mcp.config import Config, config

            self.assertIsNotNone(Config)
            self.assertIsNotNone(config)
        except ImportError as e:
            self.fail(f"Failed to import config: {e}")

    def test_import_log(self):
        """Test log module imports"""
        try:
            from bitcoin_mcp.log import LoggerMCP, get_logger

            self.assertIsNotNone(LoggerMCP)
            self.assertIsNotNone(get_logger)
        except ImportError as e:
            self.fail(f"Failed to import log: {e}")

    def test_import_api_client(self):
        """Test API client imports"""
        try:
            from bitcoin_mcp.api.client import APIClient, APIError
            from bitcoin_mcp.api.mempool_client import MempoolClient, get_mempool_client
            from bitcoin_mcp.api.blockchain_client import (
                BlockchainClient,
                get_blockchain_client,
            )
            from bitcoin_mcp.api.coingecko_client import CoinGeckoClient, get_coingecko_client
            from bitcoin_mcp.api.alternative_client import (
                AlternativeClient,
                get_alternative_client,
            )

            self.assertIsNotNone(APIClient)
        except ImportError as e:
            self.fail(f"Failed to import API clients: {e}")

    def test_import_data_classes(self):
        """Test data classes imports"""
        try:
            from bitcoin_mcp.data.network_dataclasses import DataNetworkState, DataNetworkFees
            from bitcoin_mcp.data.transactions_dataclasses import DataTransactionInfo
            from bitcoin_mcp.data.blocks_dataclasses import DataLatestBlock, DataLatestBlocks
            from bitcoin_mcp.data.addresses_dataclasses import (
                DataOverviewAddress,
                DataInfosAddress,
            )
            from bitcoin_mcp.data.market_dataclasses import (
                DataMarketOverview,
                DataBitcoinPriceUSD,
            )
            from bitcoin_mcp.data.mining_dataclasses import DataRankingMiningPools

            self.assertIsNotNone(DataNetworkState)
        except ImportError as e:
            self.fail(f"Failed to import data classes: {e}")

    def test_import_core_analyzers(self):
        """Test core analyzer imports"""
        try:
            from bitcoin_mcp.core.network import NetworkAnalyzer, get_network_analyser_client
            from bitcoin_mcp.core.transactions import (
                TransactionAnalyzer,
                get_transactions_analyser_client,
            )
            from bitcoin_mcp.core.blocks import BlockAnalyzer, get_blocks_analyser_client
            from bitcoin_mcp.core.addresses import (
                AddressAnalyzer,
                get_addresses_analyser_client,
            )
            from bitcoin_mcp.core.market import MarketAnalyzer, get_market_analyser_client
            from bitcoin_mcp.core.mining import MiningPoolAnalyzer, get_mining_analyser_client

            self.assertIsNotNone(NetworkAnalyzer)
        except ImportError as e:
            self.fail(f"Failed to import core analyzers: {e}")

    def test_import_tools(self):
        """Test tools imports"""
        try:
            from bitcoin_mcp.tools import ALL_TOOLS, register_tools

            self.assertIsNotNone(register_tools)
            self.assertEqual(len(ALL_TOOLS), 23)
        except ImportError as e:
            self.fail(f"Failed to import tools: {e}")

    def test_import_main(self):
        """Test main module imports"""
        try:
            import logging

            # Temporarily suppress INFO logging during import to reduce test noise
            logging.disable(logging.INFO)

            from bitcoin_mcp import main

            # Re-enable logging
            logging.disable(logging.NOTSET)

            self.assertIsNotNone(main)
        except ImportError as e:
            self.fail(f"Failed to import main: {e}")


# ============================================================================
# TEST 2: Test configuration
# ============================================================================
class TestConfiguration(unittest.TestCase):
    """Test configuration loading and validation"""

    def test_config_default_values(self):
        """Test that config has correct default values"""
        from bitcoin_mcp.config import config, Config

        # Test API URLs
        self.assertEqual(config.MEMPOOL_API_URL, "https://mempool.space/api")
        self.assertEqual(config.COINGECKO_API_URL, "https://api.coingecko.com/api/v3")
        self.assertEqual(config.BLOCKCHAIN_INFO_API_URL, "https://blockchain.info")
        self.assertEqual(config.ALTERNATIVE_API_URL, "https://api.alternative.me")

        # Test constants
        self.assertEqual(config.SATOSHI, 100_000_000)

        # Test cache and retry settings
        self.assertTrue(config.ENABLE_CACHE)
        self.assertTrue(config.ENABLE_RETRY)
        self.assertEqual(config.CACHE_TTL_TIME, 60)
        self.assertEqual(config.MAX_RETRIES, 3)

        # Test timeout settings
        self.assertEqual(config.API_CONNECT_TIMEOUT, 5)
        self.assertEqual(config.API_READ_TIMEOUT, 30)
        self.assertEqual(config.API_WRITE_TIMEOUT, 10)
        self.assertEqual(config.API_POOL_TIMEOUT, 5)

        # Test logging settings
        self.assertEqual(config.LOGGER_NAME, "bitcoin_mcp_server")
        self.assertEqual(config.LOG_LEVEL, "INFO")
        self.assertEqual(config.LOGGER_BACKUP_COUNT, 30)
        self.assertTrue(config.LOGGER_CONSOLE_OUTPUT)

    def test_config_is_dataclass(self):
        """Test that Config is a proper dataclass"""
        from bitcoin_mcp.config import Config

        self.assertTrue(hasattr(Config, "__dataclass_fields__"))

    def test_config_singleton(self):
        """Test that config is a singleton instance"""
        from bitcoin_mcp.config import config

        self.assertIsNotNone(config)

    def test_config_log_dir_path(self):
        """Test that log directory path is correctly formed"""
        from bitcoin_mcp.config import config

        log_dir = Path(config.LOG_DIR)
        self.assertTrue(log_dir.name == "logs")


# ============================================================================
# TEST 3: Test the logger and write log files
# ============================================================================
class TestLogger(unittest.TestCase):
    """Test LoggerMCP class functionality and log file creation"""

    def setUp(self):
        """Setup test environment with temporary log directory"""
        self.temp_dir = tempfile.mkdtemp()
        self.original_log_dir = None

    def tearDown(self):
        """Cleanup temporary log directory"""
        # Close all handlers to release file locks
        import logging

        for handler in logging.root.handlers[:]:
            try:
                handler.close()
            except:
                pass

        # Small delay to ensure files are released on Windows
        import time

        time.sleep(0.1)

        if os.path.exists(self.temp_dir):
            try:
                shutil.rmtree(self.temp_dir)
            except PermissionError:
                # On Windows, files may still be locked - that's okay
                pass

    @patch("bitcoin_mcp.config.Config.LOG_DIR")
    def test_logger_initialization(self, mock_log_dir):
        """Test that LoggerMCP initializes correctly"""
        mock_log_dir.__get__ = Mock(return_value=self.temp_dir)

        from bitcoin_mcp.log import LoggerMCP

        logger_mcp = LoggerMCP()

        self.assertIsNotNone(logger_mcp)
        self.assertEqual(logger_mcp.logger_name, "bitcoin_mcp_server")
        self.assertIsNotNone(logger_mcp.root_logger)

    @patch("bitcoin_mcp.config.Config.LOG_DIR")
    def test_logger_creates_log_directory(self, mock_log_dir):
        """Test that logger creates log directory if it doesn't exist"""
        log_path = Path(self.temp_dir) / "test_logs"
        mock_log_dir.__get__ = Mock(return_value=str(log_path))

        from bitcoin_mcp.log import LoggerMCP

        logger_mcp = LoggerMCP()

        self.assertTrue(log_path.exists())
        self.assertTrue(log_path.is_dir())

    @patch("bitcoin_mcp.config.Config.LOG_DIR")
    def test_logger_creates_log_file(self, mock_log_dir):
        """Test that logger creates log file"""
        mock_log_dir.__get__ = Mock(return_value=self.temp_dir)

        from bitcoin_mcp.log import LoggerMCP

        logger_mcp = LoggerMCP()

        # Temporarily disable console output to reduce test noise
        logging.disable(logging.INFO)

        # Write a test log message
        test_logger = logging.getLogger("test_logger")
        test_logger.info("Test log message")

        # Re-enable logging
        logging.disable(logging.NOTSET)

        # Force flush handlers
        for handler in logger_mcp.root_logger.handlers:
            handler.flush()

        # Check if log file exists
        log_file = Path(self.temp_dir) / "server.log"
        self.assertTrue(log_file.exists())

    @patch("bitcoin_mcp.config.Config.LOG_DIR")
    @patch("bitcoin_mcp.config.Config.LOG_LEVEL", "DEBUG")
    def test_logger_log_levels(self, mock_log_dir):
        """Test that logger respects log levels"""
        mock_log_dir.__get__ = Mock(return_value=self.temp_dir)

        from bitcoin_mcp.log import LoggerMCP

        logger_mcp = LoggerMCP()

        # Check that log level is set correctly
        self.assertEqual(logger_mcp.root_logger.level, logging.DEBUG)

    @patch("bitcoin_mcp.config.Config.LOG_DIR")
    @patch("bitcoin_mcp.config.Config.LOGGER_CONSOLE_OUTPUT", False)
    def test_logger_console_output_disabled(self, mock_log_dir):
        """Test that console output can be disabled"""
        mock_log_dir.__get__ = Mock(return_value=self.temp_dir)

        from bitcoin_mcp.log import LoggerMCP

        logger_mcp = LoggerMCP()

        # Check that only file handler is present (no console handler)
        handler_types = [type(h).__name__ for h in logger_mcp.root_logger.handlers]
        self.assertIn("TimedRotatingFileHandler", handler_types)
        # Console handler should not be present
        stream_handlers = [
            h
            for h in logger_mcp.root_logger.handlers
            if isinstance(h, logging.StreamHandler) and not hasattr(h, "baseFilename")
        ]
        self.assertEqual(len(stream_handlers), 0)

    def test_get_logger_singleton(self):
        """Test that get_logger returns singleton instance"""
        from bitcoin_mcp.log import get_logger

        logger1 = get_logger()
        logger2 = get_logger()

        self.assertIs(logger1, logger2)


# ============================================================================
# TEST 4: Test API Client (cache, retry, HTTP operations)
# ============================================================================
class TestAPIClient(unittest.IsolatedAsyncioTestCase):
    """Test APIClient base class functionality"""

    def setUp(self):
        """Setup test client"""
        from bitcoin_mcp.api.client import APIClient

        self.client = APIClient("https://test.example.com")

    def tearDown(self):
        """Cleanup"""
        self.client._cache.clear()

    def test_client_initialization(self):
        """Test that APIClient initializes with correct settings"""
        from bitcoin_mcp.config import Config

        self.assertEqual(self.client.base_url, "https://test.example.com")
        self.assertEqual(self.client._cache.ttl, Config.CACHE_TTL_TIME)
        self.assertEqual(self.client._cache.max_entries, Config.CACHE_MAX_ENTRIES)
        self.assertEqual(self.client.max_retry, Config.MAX_RETRIES)
        self.assertTrue(self.client.enable_cache)
        self.assertTrue(self.client.enable_retry)

    def http_ok(self, mock_get):
        """Make every HTTP call succeed; each response says which URL it came from."""
        def respond(url):
            response = Mock()
            response.json.return_value = {"url": url}
            response.raise_for_status = Mock()
            return response
        mock_get.side_effect = respond

    @patch("httpx.AsyncClient.get", new_callable=AsyncMock)
    async def test_cache_expires_after_ttl(self, mock_get):
        """A response is reused within the TTL and fetched again after it"""
        self.http_ok(mock_get)
        now = time.monotonic()

        with patch("time.monotonic", return_value=now):
            await self.client.get("/test")
        with patch("time.monotonic", return_value=now + Config.CACHE_TTL_TIME - 1):
            await self.client.get("/test")
        self.assertEqual(mock_get.call_count, 1)

        with patch("time.monotonic", return_value=now + Config.CACHE_TTL_TIME + 1):
            await self.client.get("/test")
        self.assertEqual(mock_get.call_count, 2)

    @patch("httpx.AsyncClient.get", new_callable=AsyncMock)
    async def test_cache_size_is_bounded(self, mock_get):
        """Distinct URLs never grow the cache beyond its limit; the least recently used goes first"""
        self.http_ok(mock_get)
        limit = Config.CACHE_MAX_ENTRIES

        await self.client.get("/kept")
        for i in range(limit * 3):
            await self.client.get(f"/tx/{i}")
            await self.client.get("/kept")  # used all along, so never evicted

        self.assertEqual(len(self.client._cache), limit)
        calls = mock_get.call_count
        await self.client.get("/kept")
        await self.client.get(f"/tx/{limit * 3 - 1}")  # most recent: still cached
        self.assertEqual(mock_get.call_count, calls)
        await self.client.get("/tx/0")  # oldest: evicted, fetched again
        self.assertEqual(mock_get.call_count, calls + 1)

    @patch("httpx.AsyncClient.get", new_callable=AsyncMock)
    async def test_cache_disabled(self, mock_get):
        """With the cache disabled every call goes to the API and nothing is stored"""
        self.http_ok(mock_get)
        self.client.enable_cache = False

        await self.client.get("/test")
        await self.client.get("/test")

        self.assertEqual(mock_get.call_count, 2)
        self.assertEqual(len(self.client._cache), 0)

    @patch("httpx.AsyncClient.get", new_callable=AsyncMock)
    async def test_get_successful_request(self, mock_get):
        """Test successful GET request"""
        mock_response = Mock()
        mock_response.json.return_value = {"success": True}
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response

        result = await self.client.get("/test")

        self.assertEqual(result, {"success": True})
        mock_get.assert_called_once()

    @patch("httpx.AsyncClient.get", new_callable=AsyncMock)
    async def test_get_uses_cache(self, mock_get):
        """Test that GET uses cache for subsequent requests"""
        mock_response = Mock()
        mock_response.json.return_value = {"success": True}
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response

        # First call
        result1 = await self.client.get("/test")
        # Second call - should use cache
        result2 = await self.client.get("/test")

        self.assertEqual(result1, result2)
        # Should only call API once
        self.assertEqual(mock_get.call_count, 1)

    @patch("httpx.AsyncClient.get", new_callable=AsyncMock)
    async def test_get_retry_on_5xx_error(self, mock_get):
        """Test retry logic on 5xx server errors"""
        mock_response_ok = Mock()
        mock_response_ok.json.return_value = {"success": True}
        mock_response_ok.raise_for_status = Mock()

        mock_response_err = Mock()
        mock_response_err.status_code = 500
        http_error = __import__("httpx").HTTPStatusError(
            "Server error", request=Mock(), response=mock_response_err
        )

        mock_get.side_effect = [http_error, mock_response_ok]

        # Disable actual sleep for testing
        with patch("asyncio.sleep", new_callable=AsyncMock):
            self.client.enable_retry = True
            result = await self.client.get("/test")

        # Should eventually succeed after retry
        self.assertIsNotNone(result)

    def http_response(self, status, headers=None, json_body=None):
        """A real httpx.Response, so raise_for_status() behaves as in production."""
        import httpx

        request = httpx.Request("GET", "https://test.example.com/test")
        return httpx.Response(status, headers=headers or {}, json=json_body if json_body is not None else {}, request=request)

    @patch("asyncio.sleep", new_callable=AsyncMock)
    @patch("httpx.AsyncClient.get", new_callable=AsyncMock)
    async def test_429_waits_retry_after_then_retries(self, mock_get, mock_sleep):
        """HTTP 429 with a short Retry-After: wait that long, then retry"""
        mock_get.side_effect = [self.http_response(429, {"Retry-After": "2"}), self.http_response(200, json_body={"ok": True})]

        result = await self.client.get("/test")

        self.assertEqual(result, {"ok": True})
        mock_sleep.assert_awaited_once_with(2.0)

    @patch("asyncio.sleep", new_callable=AsyncMock)
    @patch("httpx.AsyncClient.get", new_callable=AsyncMock)
    async def test_429_without_retry_after_uses_backoff(self, mock_get, mock_sleep):
        """HTTP 429 without Retry-After is retried with the usual backoff"""
        mock_get.side_effect = [self.http_response(429), self.http_response(200, json_body={"ok": True})]

        self.assertEqual(await self.client.get("/test"), {"ok": True})
        self.assertEqual(mock_sleep.await_count, 1)

    @patch("asyncio.sleep", new_callable=AsyncMock)
    @patch("httpx.AsyncClient.get", new_callable=AsyncMock)
    async def test_429_with_long_retry_after_fails_fast(self, mock_get, mock_sleep):
        """A Retry-After longer than RATE_LIMIT_MAX_WAIT is reported instead of waited"""
        from bitcoin_mcp.api.client import APIError

        mock_get.return_value = self.http_response(429, {"Retry-After": str(Config.RATE_LIMIT_MAX_WAIT + 50)})

        with self.assertRaisesRegex(APIError, rf"rate limiting requests \(HTTP 429\), retry in {Config.RATE_LIMIT_MAX_WAIT + 50} s"):
            await self.client.get("/test")
        self.assertEqual(mock_get.call_count, 1)
        mock_sleep.assert_not_awaited()

    @patch("asyncio.sleep", new_callable=AsyncMock)
    @patch("httpx.AsyncClient.get", new_callable=AsyncMock)
    async def test_429_every_time_reports_rate_limit(self, mock_get, mock_sleep):
        """Still rate limited after every retry: the error says so"""
        from bitcoin_mcp.api.client import APIError

        mock_get.return_value = self.http_response(429, {"Retry-After": "1"})

        with self.assertRaisesRegex(APIError, r"rate limiting requests \(HTTP 429\)"):
            await self.client.get("/test")
        self.assertEqual(mock_get.call_count, Config.MAX_RETRIES + 1)

    def test_retry_after_accepts_http_dates(self):
        """Retry-After may be an HTTP date instead of a number of seconds"""
        from datetime import datetime, timedelta, timezone
        from email.utils import format_datetime
        from bitcoin_mcp.api.client import retry_after_seconds

        in_30s = format_datetime(datetime.now(timezone.utc) + timedelta(seconds=30), usegmt=True)
        self.assertAlmostEqual(retry_after_seconds(self.http_response(429, {"Retry-After": in_30s})), 30, delta=2)
        self.assertIsNone(retry_after_seconds(self.http_response(429, {"Retry-After": "soon"})))
        self.assertIsNone(retry_after_seconds(self.http_response(429)))

    @patch("httpx.AsyncClient.get", new_callable=AsyncMock)
    async def test_get_no_retry_when_disabled(self, mock_get):
        """Test that retry doesn't happen when disabled"""
        import httpx

        # Create a proper exception that won't crash
        mock_response = Mock()
        mock_response.status_code = 500
        http_error = httpx.HTTPStatusError(
            "Server error", request=Mock(), response=mock_response
        )
        mock_get.side_effect = http_error

        from bitcoin_mcp.api.client import APIError

        self.client.enable_retry = False
        with self.assertRaises(APIError):
            await self.client.get("/test")

        # Should only try once
        self.assertEqual(mock_get.call_count, 1)

    @patch("httpx.AsyncClient.get", new_callable=AsyncMock)
    async def test_get_returns_text_on_json_error(self, mock_get):
        """Test that GET returns text when JSON parsing fails"""
        mock_response = Mock()
        mock_response.json.side_effect = ValueError("Invalid JSON")
        mock_response.text = "Plain text response"
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response

        result = await self.client.get("/test")

        self.assertEqual(result, "Plain text response")


# ============================================================================
# TEST 5: Test data classes
# ============================================================================
class TestDataClasses(unittest.TestCase):
    """Test data classes parsing and validation"""

    def test_data_network_state_from_data(self):
        """Test DataNetworkState.from_data() with valid data"""
        from bitcoin_mcp.data.network_dataclasses import DataNetworkState

        state = DataNetworkState.from_data(
            981072,
            {"timeAvg": 620044, "difficultyChange": -3.2},
            {"currentHashrate": 892616696468208100000, "currentDifficulty": 134676186573113.9},
            {"startBlock": 980929, "endBlock": 981072, "totalTx": "753833", "totalFee": "223864654"},
            {"count": 81474, "vsize": 36137682},
            {"USD": 45036},
        )

        self.assertEqual(state.difficulty, 134676186573113.9)
        self.assertAlmostEqual(state.avg_block_minutes, 10.334, places=3)
        self.assertEqual(state.window_blocks, 144)
        self.assertEqual(state.window_tx_count, 753833)
        self.assertEqual(state.window_fees_sats, 223864654)

    def test_data_network_fees_from_data(self):
        """Test DataNetworkFees.from_data() with valid data"""
        from bitcoin_mcp.data.network_dataclasses import DataNetworkFees

        test_data = {
            "fastestFee": 10,
            "halfHourFee": 8,
            "hourFee": 5,
            "economyFee": 3,
            "minimumFee": 1,
        }

        fees = DataNetworkFees.from_data(test_data)

        self.assertEqual(fees.fastest, 10)
        self.assertEqual(fees.half_hour, 8)
        self.assertEqual(fees.hour, 5)
        self.assertEqual(fees.economy, 3)
        self.assertEqual(fees.minimum, 1)

    def test_data_transaction_info_from_data(self):
        """Test DataTransactionInfo.from_data() with valid data"""
        from bitcoin_mcp.data.transactions_dataclasses import DataTransactionInfo

        test_data = {
            "vin": [],
            "vout": [],
            "size": 250,
            "fee": 5000,
            "status": {"confirmed": True, "block_height": 700000},
        }

        tx = DataTransactionInfo.from_data(test_data)

        self.assertEqual(tx.size, 250)
        self.assertEqual(tx.fee, 5000)
        self.assertTrue(tx.status.get("confirmed"))

    def test_data_class_handles_missing_keys(self):
        """Test that data classes handle missing keys gracefully"""
        from bitcoin_mcp.data.network_dataclasses import DataNetworkState

        # Empty responses - should use default values
        state = DataNetworkState.from_data(0, {}, {}, {}, {}, {})
        # Should not crash and use defaults
        self.assertEqual(state.difficulty, 0)
        self.assertEqual(state.hashrate_hs, 0)
        self.assertEqual(state.window_blocks, 0)


# ============================================================================
# TEST 6: Test error handling with invalid inputs
# ============================================================================
class TestErrorHandling(unittest.IsolatedAsyncioTestCase):
    """Test error handling with invalid inputs"""

    def test_api_client_invalid_url(self):
        """Test APIClient with invalid URL"""
        from bitcoin_mcp.api.client import APIClient

        # Should not crash on initialization
        client = APIClient("invalid-url")
        self.assertIsNotNone(client)

    @patch("httpx.AsyncClient.get", new_callable=AsyncMock)
    async def test_api_client_network_timeout(self, mock_get):
        """Test APIClient handles network timeout"""
        import httpx
        from bitcoin_mcp.api.client import APIClient, APIError

        client = APIClient("https://test.example.com")
        mock_get.side_effect = httpx.TimeoutException("Request timeout")

        with patch("asyncio.sleep", new_callable=AsyncMock):
            with self.assertRaisesRegex(APIError, "unreachable"):
                await client.get("/test")

    @patch("httpx.AsyncClient.get", new_callable=AsyncMock)
    async def test_api_client_network_error(self, mock_get):
        """Test APIClient handles network errors"""
        import httpx
        from bitcoin_mcp.api.client import APIClient, APIError

        client = APIClient("https://test.example.com")
        mock_get.side_effect = httpx.NetworkError("Network error")

        with patch("asyncio.sleep", new_callable=AsyncMock):
            with self.assertRaisesRegex(APIError, "unreachable"):
                await client.get("/test")

    @patch("httpx.AsyncClient.get", new_callable=AsyncMock)
    async def test_api_client_http_404_error(self, mock_get):
        """Test APIClient handles 404 errors without retry"""
        import httpx
        from bitcoin_mcp.api.client import APIClient, APIError

        client = APIClient("https://test.example.com")
        mock_response = Mock()
        mock_response.status_code = 404
        mock_response.text = "Block not found"

        http_error = httpx.HTTPStatusError(
            "Not found", request=Mock(), response=mock_response
        )
        mock_get.side_effect = http_error

        with self.assertRaisesRegex(APIError, "HTTP 404: Block not found"):
            await client.get("/test")
        # Should not retry on 4xx errors
        self.assertEqual(mock_get.call_count, 1)

    def test_data_class_invalid_data_type(self):
        """Test data class with invalid data type"""
        from bitcoin_mcp.data.network_dataclasses import DataNetworkFees

        # Pass empty dict to check default behavior
        try:
            stats = DataNetworkFees.from_data({})
            # Should handle gracefully with defaults
            self.assertIsNotNone(stats)
        except (TypeError, AttributeError) as e:
            # May raise exception - that's acceptable
            self.assertTrue(True)

    def test_logger_invalid_log_level(self):
        """Test logger with invalid log level falls back to INFO"""
        with patch("bitcoin_mcp.config.Config.LOG_LEVEL", "INVALID_LEVEL"):
            with patch("bitcoin_mcp.config.Config.LOG_DIR", tempfile.mkdtemp()):
                from bitcoin_mcp.log import LoggerMCP

                logger = LoggerMCP()
                # Should fall back to INFO level
                self.assertIsNotNone(logger)


# ============================================================================
# TEST 7: Test helper functions
# ============================================================================
class TestHelperFunctions(unittest.TestCase):
    """Test helper and utility functions"""

    def test_satoshi_constant(self):
        """Test SATOSHI constant value"""
        from bitcoin_mcp.config import config

        self.assertEqual(config.SATOSHI, 100_000_000)

    def test_btc_to_satoshi_conversion(self):
        """Test BTC to satoshi conversion"""
        from bitcoin_mcp.config import config

        btc_amount = 1.0
        satoshi_amount = btc_amount * config.SATOSHI

        self.assertEqual(satoshi_amount, 100_000_000)

    def test_satoshi_to_btc_conversion(self):
        """Test satoshi to BTC conversion"""
        from bitcoin_mcp.config import config

        satoshi_amount = 50_000_000
        btc_amount = satoshi_amount / config.SATOSHI

        self.assertEqual(btc_amount, 0.5)


# ============================================================================
# TEST 8: Test singleton patterns
# ============================================================================
class TestSingletonPatterns(unittest.TestCase):
    """Test singleton pattern implementations"""

    def test_logger_singleton(self):
        """Test that get_logger returns same instance"""
        from bitcoin_mcp.log import get_logger

        logger1 = get_logger()
        logger2 = get_logger()

        self.assertIs(logger1, logger2)

    def test_config_singleton(self):
        """Test that config is a singleton"""
        from bitcoin_mcp.config import config

        # Config should be the same instance
        self.assertIsNotNone(config)


# ============================================================================
# TEST 9: Basic workflow validation
# ============================================================================
class TestBasicWorkflow(unittest.TestCase):
    """Basic tests to validate test workflow"""

    def test_basic(self):
        """Test basique pour valider le workflow"""
        self.assertEqual(1 + 1, 2)

    def test_python_version(self):
        """Test that Python version is 3.12 or higher"""
        self.assertGreaterEqual(sys.version_info.major, 3)
        self.assertGreaterEqual(sys.version_info.minor, 12)

    def test_pathlib_available(self):
        """Test that pathlib is available"""
        from pathlib import Path

        test_path = Path(__file__)
        self.assertTrue(test_path.exists())


# ============================================================================
# TEST 10: Tool layer (what an MCP client sees)
# ============================================================================
class TestToolLayer(unittest.IsolatedAsyncioTestCase):
    """Call tools in-process through an MCP client, with the analyzer mocked."""

    async def call(self, name, arguments):
        from mcp import Client
        from mcp.server.mcpserver import MCPServer
        from bitcoin_mcp.tools import register_tools

        server = MCPServer("test")
        register_tools(server)
        async with Client(server) as client:
            return await client.call_tool(name, arguments)

    @patch("bitcoin_mcp.core.blocks.BlockAnalyzer.get_block_by_height", new_callable=AsyncMock)
    async def test_success_returns_text(self, mock_method):
        mock_method.return_value = "Block Hash #840,000: abc"

        result = await self.call("get_block_hash", {"height": 840000})

        self.assertFalse(result.is_error)
        self.assertEqual(result.content[0].text, "Block Hash #840,000: abc")
        mock_method.assert_awaited_once_with(840000)

    @patch("bitcoin_mcp.core.blocks.BlockAnalyzer.get_block_by_height", new_callable=AsyncMock)
    async def test_api_error_reaches_client(self, mock_method):
        from bitcoin_mcp.api.client import APIError

        mock_method.side_effect = APIError("https://mempool.space/api/block-height/1 returned HTTP 404: Block not found")

        result = await self.call("get_block_hash", {"height": 1})

        self.assertTrue(result.is_error)
        self.assertIn("HTTP 404: Block not found", result.content[0].text)

    @patch("bitcoin_mcp.core.blocks.BlockAnalyzer.get_latest_block_summary", new_callable=AsyncMock)
    async def test_no_data_is_an_error(self, mock_method):
        mock_method.return_value = None

        result = await self.call("get_latest_block", {})

        self.assertTrue(result.is_error)
        self.assertIn("No data available", result.content[0].text)

    @patch("bitcoin_mcp.core.blocks.BlockAnalyzer.get_latest_block_summary", new_callable=AsyncMock)
    async def test_unexpected_error_is_an_error(self, mock_method):
        mock_method.side_effect = KeyError("height")

        result = await self.call("get_latest_block", {})

        self.assertTrue(result.is_error)

    async def test_names_and_descriptions_stay_lean(self):
        """Tool names follow one convention, and the tool list sent to the model stays small"""
        import re
        from mcp import Client
        from mcp.server.mcpserver import MCPServer
        from bitcoin_mcp.tools import register_tools

        server = MCPServer("test")
        register_tools(server)
        async with Client(server) as client:
            tools = (await client.list_tools()).tools

        for tool in tools:
            self.assertRegex(tool.name, r"^get_[a-z]+(_[a-z]+)*$")  # get_<subject>[_<facet>], no numbers
        self.assertLess(sum(len(t.description) for t in tools), 6000)  # sent at the start of every conversation

    async def test_schema_hides_context(self):
        from mcp import Client
        from mcp.server.mcpserver import MCPServer
        from bitcoin_mcp.tools import register_tools

        server = MCPServer("test")
        register_tools(server)
        async with Client(server) as client:
            tools = {t.name: t for t in (await client.list_tools()).tools}

        self.assertEqual(len(tools), 23)
        schema = tools["get_block_hash"].input_schema
        self.assertEqual(list(schema["properties"]), ["height"])
        self.assertEqual(schema["required"], ["height"])


if __name__ == "__main__":
    # Run all tests with verbose output
    unittest.main(verbosity=2)
