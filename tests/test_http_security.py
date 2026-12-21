"""HTTP mode protections, exercised through the real app with Starlette's TestClient."""
import unittest
from unittest.mock import patch

from mcp.server.mcpserver import MCPServer
from starlette.testclient import TestClient

from bitcoin_mcp.http_app import HttpSettings, build_http_app, register_health_route

INITIALIZE = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}},
}
MCP_HEADERS = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
LOCAL = "http://127.0.0.1:3000"


def client(settings: HttpSettings = HttpSettings(), base_url: str = LOCAL) -> TestClient:
    server = MCPServer("test")  # one per test: a session manager runs only once
    register_health_route(server)
    return TestClient(build_http_app(server, settings), base_url=base_url)


def initialize(c: TestClient, **headers):
    return c.post("/mcp", json=INITIALIZE, headers={**MCP_HEADERS, **headers})


def preflight(c: TestClient, origin: str):
    return c.options("/mcp", headers={
        "Origin": origin,
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type",
    })


class TestDefaults(unittest.TestCase):
    def test_listens_on_loopback_by_default(self):
        with patch.dict("os.environ", {}, clear=True):
            self.assertEqual(HttpSettings.from_args(3000, None, None, None).host, "127.0.0.1")

    def test_local_client_works(self):
        with client() as c:
            self.assertEqual(initialize(c).status_code, 200)
            self.assertEqual(c.get("/health").json()["status"], "healthy")

    def test_foreign_host_header_is_rejected(self):
        # DNS rebinding: a page on attacker.example resolves its name to 127.0.0.1.
        with client(base_url="http://attacker.example:3000") as c:
            self.assertEqual(initialize(c).status_code, 421)

    def test_foreign_origin_is_rejected(self):
        with client() as c:
            self.assertEqual(initialize(c, Origin="https://evil.example").status_code, 403)
            response = preflight(c, "https://evil.example")
            self.assertNotIn("access-control-allow-origin", response.headers)

    def test_local_origin_gets_cors_without_credentials(self):
        with client() as c:
            response = preflight(c, "http://localhost:6274")  # e.g. MCP Inspector
            self.assertEqual(response.headers["access-control-allow-origin"], "http://localhost:6274")
            self.assertNotIn("access-control-allow-credentials", response.headers)
            self.assertEqual(initialize(c, Origin="http://localhost:6274").status_code, 200)


class TestExposedServer(unittest.TestCase):
    def test_allowed_host_and_origin(self):
        settings = HttpSettings(host="0.0.0.0", allowed_hosts=["mcp.example.com"], allowed_origins=["https://app.example.com"])
        with client(settings, base_url="https://mcp.example.com") as c:
            self.assertEqual(initialize(c, Origin="https://app.example.com").status_code, 200)
            self.assertEqual(preflight(c, "https://app.example.com").headers["access-control-allow-origin"], "https://app.example.com")
            self.assertEqual(initialize(c, Origin="https://other.example").status_code, 403)
        with client(settings, base_url="http://mcp.example.com:8443") as c:
            self.assertEqual(initialize(c).status_code, 200)  # any port of an allowed host

    def test_token_is_required_when_set(self):
        settings = HttpSettings(auth_token="s3cret")
        with client(settings) as c:
            self.assertEqual(initialize(c).status_code, 401)
            self.assertEqual(initialize(c, Authorization="Bearer wrong").status_code, 401)
            self.assertEqual(initialize(c, Authorization="Bearer s3cret").status_code, 200)
            self.assertEqual(c.get("/health").status_code, 200)  # probes stay open
            self.assertEqual(preflight(c, "http://localhost:6274").status_code, 200)  # CORS answers first

    def test_warns_when_exposed_without_token(self):
        with self.assertLogs("bitcoin_mcp.http_app", level="WARNING") as logs:
            build_http_app(MCPServer("test"), HttpSettings(host="0.0.0.0"))
        self.assertIn("without authentication", logs.output[0])


class TestSettingsSources(unittest.TestCase):
    def test_cli_wins_over_environment_and_token_comes_from_environment(self):
        env = {
            "BITCOIN_MCP_HOST": "0.0.0.0",
            "BITCOIN_MCP_ALLOWED_HOSTS": "a.example, b.example",
            "BITCOIN_MCP_ALLOWED_ORIGINS": "https://a.example",
            "BITCOIN_MCP_AUTH_TOKEN": "tok",
        }
        with patch.dict("os.environ", env, clear=True):
            from_env = HttpSettings.from_args(3000, None, None, None)
            from_cli = HttpSettings.from_args(3000, "127.0.0.1", "c.example", None)

        self.assertEqual(from_env.host, "0.0.0.0")
        self.assertEqual(from_env.allowed_hosts, ["a.example", "b.example"])
        self.assertEqual(from_env.allowed_origins, ["https://a.example"])
        self.assertEqual(from_env.auth_token, "tok")
        self.assertEqual(from_cli.host, "127.0.0.1")
        self.assertEqual(from_cli.allowed_hosts, ["c.example"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
