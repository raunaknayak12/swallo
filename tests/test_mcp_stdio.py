"""Exercise Swallo through the actual MCP stdio transport.

Core-only installations intentionally skip these tests. The MCP integration
CI job installs the extra and explicitly verifies its import before pytest.
"""

from __future__ import annotations

import asyncio
import importlib.util
import json
import os
import subprocess
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import pytest


@asynccontextmanager
async def _connected_server(tmp_path: Path) -> AsyncIterator[Any]:
    if importlib.util.find_spec("mcp") is None:
        pytest.skip("MCP extra is not installed")

    # Import errors with an installed SDK are failures, not skips.
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    project_dir = tmp_path / "smoke-project"
    project_dir.mkdir()
    env = dict(os.environ, SWALLO_HOME=str(tmp_path / "store"))
    subprocess.run(  # noqa: S603 - trusted local interpreter and fixed arguments
        [sys.executable, "-m", "swallo", "init"],
        cwd=project_dir,
        env=env,
        check=True,
        timeout=30,
        capture_output=True,
        text=True,
    )
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "swallo", "mcp"],
        env=env,
        cwd=str(project_dir),
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            yield session


def test_mcp_stdio_tool_catalog(tmp_path: Path) -> None:
    async def verify() -> None:
        async with _connected_server(tmp_path) as session:
            tools = await session.list_tools()
            assert {tool.name for tool in tools.tools} == {
                "save_context",
                "load_context",
                "get_context",
                "verify_context",
                "merge_contexts",
                "diff",
                "list_contexts",
            }

    asyncio.run(asyncio.wait_for(verify(), timeout=60))


def test_mcp_stdio_registered_project_boundary(tmp_path: Path) -> None:
    async def verify() -> None:
        async with _connected_server(tmp_path) as session:
            rejected = await session.call_tool("list_contexts", {"project": "unknown-project"})
            assert rejected.isError

            result = await session.call_tool("list_contexts", {"project": "smoke-project"})
            assert not result.isError, result
            assert len(result.content) == 1
            text = getattr(result.content[0], "text", None)
            assert text is not None
            assert json.loads(text) == []

    asyncio.run(asyncio.wait_for(verify(), timeout=60))
