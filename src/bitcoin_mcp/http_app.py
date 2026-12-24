"""HTTP mode: the Streamable HTTP app and the protections around it.

Defaults are safe for a local server: listen on loopback only, accept only localhost
Host/Origin headers (DNS rebinding protection), CORS only for those origins, no credentials.
Exposing the server is an explicit choice: --host, --allowed-hosts, --allowed-origins and,
strongly recommended then, a bearer token in BITCOIN_MCP_AUTH_TOKEN.
"""
import hmac
import logging
import os
from dataclasses import dataclass, field

from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from starlette.applications import Starlette
from starlette.middleware.cors import CORSMiddleware
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

logger = logging.getLogger(__name__)

LOOPBACK_HOSTS = ("127.0.0.1", "localhost", "::1")
LOCAL_HOST_HEADERS = ["127.0.0.1:*", "localhost:*", "[::1]:*"]
LOCAL_ORIGINS = ["http://127.0.0.1:*", "http://localhost:*", "http://[::1]:*"]
LOCAL_ORIGIN_REGEX = r"^http://(127\.0\.0\.1|localhost|\[::1\])(:\d+)?$"
# Paths reachable without the token, so load balancers and Docker can probe the server.
PUBLIC_PATHS = ("/health",)


def _split(value: str | None) -> list[str]:
    return [item.strip() for item in (value or "").split(",") if item.strip()]


@dataclass(frozen=True)
class HttpSettings:
    """Everything that decides who can reach the HTTP server."""

    host: str = "127.0.0.1"
    port: int = 3000
    allowed_hosts: list[str] = field(default_factory=list)    # extra Host header values, e.g. "mcp.example.com"
    allowed_origins: list[str] = field(default_factory=list)  # extra browser origins, e.g. "https://app.example.com"
    auth_token: str | None = None

    @classmethod
    def from_args(cls, port: int, host: str | None, allowed_hosts: str | None, allowed_origins: str | None) -> "HttpSettings":
        """Command-line values win over environment variables; the token only comes from the environment."""
        return cls(
            host=host or os.environ.get("BITCOIN_MCP_HOST") or "127.0.0.1",
            port=port,
            allowed_hosts=_split(allowed_hosts or os.environ.get("BITCOIN_MCP_ALLOWED_HOSTS")),
            allowed_origins=_split(allowed_origins or os.environ.get("BITCOIN_MCP_ALLOWED_ORIGINS")),
            auth_token=os.environ.get("BITCOIN_MCP_AUTH_TOKEN") or None,
        )

    @property
    def is_exposed(self) -> bool:
        return self.host not in LOOPBACK_HOSTS


class BearerTokenMiddleware:
    """Reject requests without `Authorization: Bearer <token>`, except on PUBLIC_PATHS."""

    def __init__(self, app: ASGIApp, token: str):
        self.app = app
        self.expected = f"Bearer {token}".encode()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["path"] in PUBLIC_PATHS:
            await self.app(scope, receive, send)
            return
        provided = dict(scope["headers"]).get(b"authorization", b"")
        if hmac.compare_digest(provided, self.expected):
            await self.app(scope, receive, send)
            return
        response = JSONResponse({"error": "unauthorized"}, status_code=401, headers={"WWW-Authenticate": "Bearer"})
        await response(scope, receive, send)


def register_health_route(mcp: MCPServer) -> None:
    """GET /health, open even when a token is required, for Docker and load balancer probes."""

    @mcp.custom_route("/health", methods=["GET"])
    async def health_check(request):
        return JSONResponse({"status": "healthy", "service": "bitcoin_mcp_server"})


def build_http_app(mcp: MCPServer, settings: HttpSettings) -> Starlette:
    """Streamable HTTP app on /mcp with Host/Origin validation, CORS and the optional token."""
    # "mcp.example.com" also matches "mcp.example.com:<port>".
    extra_hosts = [h for host in settings.allowed_hosts for h in ([host] if ":" in host else [host, f"{host}:*"])]
    security = TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=LOCAL_HOST_HEADERS + extra_hosts,
        allowed_origins=LOCAL_ORIGINS + settings.allowed_origins,
    )
    app = mcp.streamable_http_app(host=settings.host, transport_security=security)

    # Starlette runs the last added middleware first: CORS answers preflights before the token check.
    if settings.auth_token:
        app.add_middleware(BearerTokenMiddleware, token=settings.auth_token)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_origin_regex=LOCAL_ORIGIN_REGEX,
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "Mcp-Session-Id", "Mcp-Protocol-Version", "Last-Event-ID"],
        expose_headers=["Mcp-Session-Id"],
    )

    if settings.is_exposed and not settings.auth_token:
        logger.warning(
            f"HTTP server listens on {settings.host} without authentication: anyone who can reach it can use it. "
            "Set BITCOIN_MCP_AUTH_TOKEN to require a bearer token."
        )
    return app
