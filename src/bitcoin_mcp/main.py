import logging
import argparse
from contextlib import asynccontextmanager

import uvicorn

from mcp.server.mcpserver import MCPServer

from bitcoin_mcp.http_app import HttpSettings, build_http_app, register_health_route
from bitcoin_mcp.tools import register_tools

from bitcoin_mcp.log import get_logger
from bitcoin_mcp.api import close_all_api_clients


get_logger = get_logger()
logger = logging.getLogger(__name__)
logger.info("Server starting...")

@asynccontextmanager
async def lifespan(server: MCPServer):
    """Close the shared HTTP clients when the server stops (stdio or HTTP)."""
    try:
        yield
    finally:
        await close_all_api_clients()

mcp = MCPServer("bitcoin_mcp_server", lifespan=lifespan)
logger.info("MCPServer instance initialized")

register_tools(mcp)

register_health_route(mcp)

def main() -> None:
    """Entry point of the `bitcoin-mcp` command: stdio by default, Streamable HTTP with --port."""
    parser = argparse.ArgumentParser(prog="bitcoin-mcp", description="Bitcoin MCP server (stdio by default)")
    parser.add_argument("--port", "-p", type=int, help="serve Streamable HTTP on this port instead of stdio")
    http = parser.add_argument_group("HTTP mode (with --port)")
    http.add_argument("--host", help="address to listen on (default 127.0.0.1, env BITCOIN_MCP_HOST); 0.0.0.0 exposes the server")
    http.add_argument("--allowed-hosts", help="extra Host header values, comma-separated, e.g. mcp.example.com (env BITCOIN_MCP_ALLOWED_HOSTS)")
    http.add_argument("--allowed-origins", help="extra browser origins, comma-separated, e.g. https://app.example.com (env BITCOIN_MCP_ALLOWED_ORIGINS)")
    parser.epilog = "Set BITCOIN_MCP_AUTH_TOKEN to require 'Authorization: Bearer <token>' in HTTP mode."
    args = parser.parse_args()

    if args.port:
        settings = HttpSettings.from_args(args.port, args.host, args.allowed_hosts, args.allowed_origins)
        app = build_http_app(mcp, settings)
        auth = "bearer token required" if settings.auth_token else "no authentication"
        logger.info(f"Server ready, starting HTTP MCP Server on {settings.host}:{settings.port} ({auth})...")
        uvicorn.run(app, host=settings.host, port=settings.port)
    else:
        logger.info("Server ready, starting STDIO MCP Server")
        mcp.run()


if __name__ == "__main__":
    main()
