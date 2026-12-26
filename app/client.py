import asyncio
import os
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from .contracts import TOOLS


async def invoke(name, values):
    if name not in TOOLS:
        raise ValueError("Unknown tool")
    args, result = TOOLS[name]
    payload = args.model_validate(values).model_dump()
    env = {
        key: os.environ[key]
        for key in ("DB_HOST", "DB_PORT", "TOOL_PASSWORD")
        if key in os.environ
    }
    server = StdioServerParameters(
        command=sys.executable, args=["-m", "app.server"], env=env
    )
    async with (
        asyncio.timeout(35),
        stdio_client(server) as streams,
        ClientSession(*streams) as session,
    ):
        await session.initialize()
        reply = await session.call_tool(name, payload)
        if reply.isError:
            raise RuntimeError("Tool unavailable")
        return result.model_validate(reply.structuredContent)
