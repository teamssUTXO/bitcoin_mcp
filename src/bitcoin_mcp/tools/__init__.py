"""MCP tool layer.

Every tool is a plain async function that returns markdown. `register_tools` wraps each
one with the same logging and error handling, so a failure reaches the model as a tool
error instead of an empty answer.
"""
import functools
import logging

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from bitcoin_mcp.api.client import APIError
from bitcoin_mcp.tools import (
    addresses_tools,
    blocks_tools,
    market_tools,
    mining_tools,
    network_tools,
    transactions_tools,
)

logger = logging.getLogger(__name__)

ALL_TOOLS = (
    *network_tools.TOOLS,
    *transactions_tools.TOOLS,
    *addresses_tools.TOOLS,
    *market_tools.TOOLS,
    *mining_tools.TOOLS,
    *blocks_tools.TOOLS,
)


def _as_mcp_tool(fn):
    """Add logging and ToolError reporting around a tool."""
    name = fn.__name__

    @functools.wraps(fn)
    async def tool(*args, **kwargs) -> str:
        logger.info(f"Tool called : {name}")
        try:
            result = await fn(*args, **kwargs)
        except APIError as e:
            logger.warning(f"Tool {name} failed : {e}")
            raise ToolError(f"Upstream API error: {e}") from e
        except Exception as e:
            logger.error(f"Unexpected error in tool {name} : {e}", exc_info=True)
            raise
        if result is None:
            logger.warning(f"Tool {name} returned no data")
            raise ToolError("No data available for this request.")
        logger.info(f"Tool {name} succeeded")
        return result

    return tool


def register_tools(mcp: MCPServer) -> None:
    """Register every Bitcoin tool on the server."""
    for fn in ALL_TOOLS:
        mcp.add_tool(_as_mcp_tool(fn))
    logger.info(f"{len(ALL_TOOLS)} tools registered")
