"""Talks to NASA's own public server for AI agents, and saves its instructions and tools with a date and a hash.
Run: python src/nasa_server.py
"""
import asyncio
import hashlib
import json
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

URL = "https://cmr.earthdata.nasa.gov/mcp/v1"
SAVED = Path(__file__).parents[1] / "results" / "nasa_server.json"


@asynccontextmanager
async def connect():
    """Gives the open session, NASA's instructions and its tools."""
    async with streamablehttp_client(URL, timeout=60) as (read, write, _):
        async with ClientSession(read, write) as session:
            hello = await session.initialize()
            tools = (await session.list_tools()).tools
            yield session, hello.instructions or "", tools


def fingerprint(instructions, tools):
    whole = json.dumps([instructions, [[t.name, t.description, t.inputSchema] for t in tools]], sort_keys=True)
    return hashlib.sha256(whole.encode()).hexdigest()


async def main():
    async with connect() as (session, instructions, tools):
        out = {"url": URL, "read": datetime.now(timezone.utc).isoformat(timespec="minutes"), "sha256": fingerprint(instructions, tools),
               "instructions": instructions, "tools": [{"name": t.name, "description": t.description, "schema": t.inputSchema} for t in tools]}
    SAVED.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(out["read"], out["sha256"][:12], len(instructions), "characters of instructions")
    for t in tools:
        print(t.name, len(t.description or ""), len(json.dumps(t.inputSchema)))


if __name__ == "__main__":
    asyncio.run(main())
