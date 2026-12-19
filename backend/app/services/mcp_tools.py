"""MCP client for the chat agent.

Talks to the server in mcp_server.py over MCP's in-memory transport, so no second
process is needed (which matters on a small host).
"""

import asyncio
import json
import logging

from mcp.shared.memory import create_connected_server_and_client_session

from mcp_server import mcp

logger = logging.getLogger(__name__)


async def _list_tools() -> list[dict]:
    async with create_connected_server_and_client_session(mcp._mcp_server) as session:
        result = await session.list_tools()
    # The function-tool format that LangChain's bind_tools accepts
    return [
        {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.inputSchema,
            },
        }
        for tool in result.tools
    ]


async def _call_tool(name: str, arguments: dict) -> str:
    async with create_connected_server_and_client_session(mcp._mcp_server) as session:
        result = await session.call_tool(name, arguments)
    if result.isError:
        logger.warning("MCP tool %s failed: %s", name, [c.text for c in result.content])
        return "The tool could not get that information."
    return json.dumps(result.structuredContent)


def list_tools() -> list[dict]:
    """Ask the MCP server which tools it offers."""
    return asyncio.run(_list_tools())


def call_tool(name: str, arguments: dict) -> str:
    """Run one MCP tool and return its result as JSON text."""
    return asyncio.run(_call_tool(name, arguments))
