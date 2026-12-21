# manually add project root to sys.path => entire repo becomes usable
import sys
import os
ROOT = os.path.dirname(os.path.dirname(__file__))
sys.path.append(ROOT)

import logging
import argparse
from contextlib import asynccontextmanager

import uvicorn
from starlette.responses import JSONResponse
from starlette.middleware.cors import CORSMiddleware

from mcp.server.mcpserver import MCPServer

from src.tools import register_tools

from src.log import get_logger
from src.api import close_all_api_clients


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

@mcp.custom_route("/health", methods=["GET"])
async def health_check(request):
    return JSONResponse({"status": "healthy", "service": "bitcoin_mcp_server"})

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run MCP Server")
    parser.add_argument("--port", "-p", type=int, help="Localhost port to listen on")
    args = parser.parse_args()

    if args.port:
        logger.info(f"Server ready, starting HTTP MCP Server on port {args.port}...")
        app = mcp.streamable_http_app(host="0.0.0.0")

        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
            expose_headers=["Mcp-Session-Id"],
        )

        uvicorn.run(app, host="0.0.0.0", port=args.port)
    else:
        logger.info("Server ready, starting STDIO MCP Server")
        mcp.run()
