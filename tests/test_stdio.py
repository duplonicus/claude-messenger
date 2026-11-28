"""The real server process over stdio, as a 2026-era client and as an older one sees it.

The server runs with MESSENGER_HOME in a temp folder, so it reads no real
.env, contacts or tokens and writes its log there. Nothing is sent: only
the tool list is read.
"""

import sys
from pathlib import Path

import anyio
import pytest
from mcp.client import Client
from mcp.client.stdio import StdioServerParameters, get_default_environment

from messenger import server

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize(("mode", "protocol"), [("auto", "2026-07-28"), ("legacy", "2025-11-25")])
def test_server_speaks_both_protocol_eras(mode, protocol, tmp_path):
    env = {**get_default_environment(), "MESSENGER_HOME": str(tmp_path)}
    params = StdioServerParameters(command=sys.executable, args=["-m", "messenger.server"], cwd=str(ROOT), env=env)

    async def run():
        async with Client(params, mode=mode, read_timeout_seconds=30) as client:
            assert client.protocol_version == protocol
            assert client.server_info.name == "messenger"
            # No .env in the temp home, so confirmation stays on.
            assert client.instructions == server.ALWAYS + server.CONFIRM_FIRST
            listed = await client.list_tools()
            return sorted(t.name for t in listed.tools)

    names = anyio.run(run)
    assert names == sorted(t.name for t in anyio.run(server.mcp.list_tools))
    assert (tmp_path / "logs" / "server.log").exists()
