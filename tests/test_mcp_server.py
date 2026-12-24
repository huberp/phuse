"""MCP server contract tests: the tool surface over stdio (REQ-AGENTTOOL-1 to 7)."""

from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

REPO_ROOT = Path(__file__).resolve().parent.parent
RUN_CLI = "import sys; from phuse.cli import main; sys.exit(main())"

STORE_PY = '''"""A tiny chunk store fixture."""


class ChunkStore:
    """Stores chunks keyed by path."""

    def __init__(self, root):
        self.root = root
        self.rows = {}

    def put(self, key, value):
        self.rows[key] = value

    def get(self, key):
        return self.rows.get(key)
'''

GUIDE_MD = """# Guide

## Overview

The chunk store keeps every chunk on disk.

## Maintenance

Run the indexer after large refactors.
"""


def make_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    (repo / "docs").mkdir()
    (repo / "src" / "store.py").write_text(STORE_PY)
    (repo / "docs" / "guide.md").write_text(GUIDE_MD)
    return repo


def make_env(home: Path) -> dict:
    home.mkdir(exist_ok=True)
    env = dict(os.environ)
    env.update(HOME=str(home), USERPROFILE=str(home))
    # editable installs live in the user site, which follows HOME; keep it importable
    user_site = subprocess.run(
        [sys.executable, "-m", "site", "--user-site"], capture_output=True, text=True
    ).stdout.strip()
    parts = [str(REPO_ROOT / "src")]
    if user_site:
        parts.append(user_site)
    env["PYTHONPATH"] = os.pathsep.join(parts)
    return env


@asynccontextmanager
async def server_session(repo: Path, env: dict):
    params = StdioServerParameters(
        command=sys.executable, args=["-c", RUN_CLI, "mcp"], cwd=str(repo), env=env
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            yield session


def run_flow(repo: Path, env: dict, flow):
    async def main():
        async with server_session(repo, env) as session:
            return await flow(session)

    return asyncio.run(main())


async def call_json(session, name: str, arguments: dict):
    res = await session.call_tool(name, arguments)
    text = res.content[0].text if res.content else ""
    return res, (json.loads(text) if text.strip() else None)


# tests: REQ-AGENTTOOL-1
def test_mcp_server_lists_five_tools(tmp_path):
    repo = make_repo(tmp_path)
    env = make_env(tmp_path / "home")

    async def flow(session):
        tools = (await session.list_tools()).tools
        assert [t.name for t in tools] == ["search", "symbol", "status", "index", "graph"]

    run_flow(repo, env, flow)


# tests: REQ-AGENTTOOL-2
def test_mcp_search_tool_returns_json(tmp_path):
    repo = make_repo(tmp_path)
    env = make_env(tmp_path / "home")

    async def flow(session):
        res, body = await call_json(session, "search", {"query": "store", "k": 5})
        assert not res.is_error
        assert body["count"] >= 1
        assert body["count"] == len(body["results"])
        for r in body["results"]:
            assert {"path", "line_start", "symbol", "kind", "score", "sim", "snippet"} <= set(r)
            assert len(r["snippet"]) <= 400
        assert "staleness" in body

    run_flow(repo, env, flow)


# tests: REQ-AGENTTOOL-2
def test_mcp_symbol_status_index_graph(tmp_path):
    repo = make_repo(tmp_path)
    env = make_env(tmp_path / "home")

    async def flow(session):
        res, body = await call_json(session, "symbol", {"name": "ChunkStore"})
        assert not res.is_error
        assert body["count"] >= 1
        assert any("store.py" in r["path"] for r in body["results"])

        res, st = await call_json(session, "status", {})
        assert not res.is_error
        assert {"files", "chunks", "edges", "db", "repo", "staleness"} <= set(st)

        res, ix = await call_json(session, "index", {"full": True})
        assert not res.is_error
        assert "changed" in ix

        out = repo.parent / "g.graphml"
        res, g = await call_json(session, "graph", {"out": str(out)})
        assert not res.is_error
        assert g["out"] == str(out)
        assert out.exists()

    run_flow(repo, env, flow)


# tests: REQ-AGENTTOOL-3
def test_mcp_index_on_read_refreshes(tmp_path):
    repo = make_repo(tmp_path)
    env = make_env(tmp_path / "home")

    async def flow(session):
        res, body = await call_json(session, "search", {"query": "store"})
        assert not res.is_error
        assert body["count"] >= 1

        (repo / "src" / "extra.py").write_text("def quagga_measure():\n    return 'quagga measure'\n")
        res, body = await call_json(session, "search", {"query": "quagga measure"})
        assert not res.is_error
        assert any("extra.py" in r["path"] for r in body["results"])

        (repo / "src" / "more.py").write_text("def zephyr_check():\n    return 'zephyr check'\n")
        res, body = await call_json(session, "search", {"query": "zephyr check", "refresh": False})
        assert body["count"] == 0 and body.get("no_hits") is True
        assert body["staleness"] >= 1

        res, body = await call_json(session, "search", {"query": "zephyr check"})
        assert not res.is_error
        assert any("more.py" in r["path"] for r in body["results"])

    run_flow(repo, env, flow)


# tests: REQ-AGENTTOOL-4
def test_mcp_error_surfaces_stderr(tmp_path):
    repo = make_repo(tmp_path)
    env = make_env(tmp_path / "home")

    async def flow(session):
        missing = str(repo.parent / "does-not-exist")
        res = await session.call_tool("search", {"query": "store", "repo": missing})
        assert res.is_error
        assert "error" in res.content[0].text

        res, body = await call_json(session, "symbol", {"name": "NoSuchSymbolZZZ"})
        assert not res.is_error
        assert body["count"] == 0 and body.get("no_hits") is True

    run_flow(repo, env, flow)


# tests: REQ-AGENTTOOL-5
def test_mcp_tool_descriptions(tmp_path):
    repo = make_repo(tmp_path)
    env = make_env(tmp_path / "home")

    async def flow(session):
        tools = {t.name: t.description or "" for t in (await session.list_tools()).tools}
        for name in ("search", "symbol"):
            assert "score" in tools[name] and "sim" in tools[name]
            assert "No-hits means not found" in tools[name]
        for name in ("status", "index", "graph"):
            assert "not an error" in tools[name]

    run_flow(repo, env, flow)


# tests: REQ-AGENTTOOL-6
def test_agent_tool_docs_exist():
    doc = REPO_ROOT / "docs" / "agent-tool.md"
    assert doc.exists()
    text = doc.read_text()
    for client in ("Copilot", "Claude Code", "Mistral Studio"):
        assert client in text
    readme = (REPO_ROOT / "README.md").read_text()
    assert "docs/agent-tool.md" in readme


# tests: REQ-AGENTTOOL-7
def test_mcp_server_client_neutral():
    src = (REPO_ROOT / "src" / "phuse" / "mcp_server.py").read_text().lower()
    for marker in ("copilot", "claude", "mistral", "studio", "cursor", "user-agent", "client_info"):
        assert marker not in src
