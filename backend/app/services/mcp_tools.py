"""MCP client for the chat agent.

Talks to the server in mcp_server.py over MCP's in-memory transport, so no second
process is needed (which matters on a small host).
"""

import asyncio
import json
import logging

from mcp import Client

from mcp_server import mcp

logger = logging.getLogger(__name__)


async def _list_tools() -> list[dict]:
    async with Client(mcp) as client: #inmemory transport
        result = await client.list_tools()
    # The function-tool format that LangChain's bind_tools accepts
    return [
        {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.input_schema,
            },
        }
        for tool in result.tools
    ]


async def _call_tool(name: str, arguments: dict) -> str:
    async with Client(mcp) as client:
        result = await client.call_tool(name, arguments)
    if result.is_error:
        logger.warning("MCP tool %s failed: %s", name, [c.text for c in result.content])
        return "The tool could not get that information."
    return json.dumps(result.structured_content)


def list_tools() -> list[dict]:
    """Ask the MCP server which tools it offers."""
    return asyncio.run(_list_tools())


def call_tool(name: str, arguments: dict) -> str:
    """Run one MCP tool and return its result as JSON text."""
    return asyncio.run(_call_tool(name, arguments))
