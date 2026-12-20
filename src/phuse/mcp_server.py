"""MCP stdio server: every tool call executes the CLI in a subprocess."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

RUN_CLI = "import sys; from phuse.cli import main; sys.exit(main())"

mcp = MCPServer(
    name="phuse",
    instructions="Local semantic code search over the repository the server was launched in.",
)


# implements: REQ-AGENTTOOL-2, REQ-AGENTTOOL-3, REQ-AGENTTOOL-4, D-PHUSE-34
def _run_cli(argv: list[str], repo: str | None) -> dict:
    # handlers only build argv, run the CLI subprocess, and map the exit code
    if repo and not Path(repo).is_dir():
        # a bad repo is a tool error, never an empty result
        raise ToolError(f"error: repo not found: {repo}")
    proc = subprocess.run(
        [sys.executable, "-c", RUN_CLI, *argv], capture_output=True, text=True, cwd=repo
    )
    if proc.returncode == 2:
        # exit 2 stays an error carrying the CLI's stderr
        raise ToolError(proc.stderr.strip() or "error: phuse command failed")
    body = json.loads(proc.stdout) if proc.stdout.strip() else {}
    if proc.returncode == 1:
        # exit 1 is a successful no-hits result, marked, never a failure
        return {"no_hits": True, **body}
    return body


@mcp.tool(description=(
    "Hybrid semantic + full-text search over the repository. Use it to find where something "
    "is implemented or specified before reading files. score is rank-relative; sim is the "
    "absolute cosine similarity and the honest strength signal — do not trust score=1.0 "
    "blindly. No-hits means not found — reformulate the query or use the symbol tool."
))
def search(query: str, k: int = 10, kind: str | None = None,
           refresh: bool = True, repo: str | None = None) -> str:
    argv = ["q", query, "-k", str(k), "--json"]
    if kind:
        argv += ["--kind", kind]
    if not refresh:
        # the per-invocation opt-out
        argv += ["--no-refresh"]
    return json.dumps(_run_cli(argv, repo))


@mcp.tool(description=(
    "Look up a code or spec symbol by name, exact or fuzzy, including spec anchors like "
    "REQ-XXX-1. score is rank-relative; sim is the absolute cosine similarity. "  # phuse-fixture
    "No-hits means not found — check the spelling or use the search tool."
))
def symbol(name: str, refresh: bool = True, repo: str | None = None) -> str:
    argv = ["sym", name, "--json"]
    if not refresh:
        argv += ["--no-refresh"]
    return json.dumps(_run_cli(argv, repo))


@mcp.tool(description=(
    "Report index statistics and the staleness count: how many indexed files differ from "
    "the working tree. A result is always returned; an empty index is a result, not an error."
))
def status(repo: str | None = None) -> str:
    return json.dumps(_run_cli(["status", "--json"], repo))


@mcp.tool(description=(
    "Incrementally index the repository; unchanged files are not re-embedded. full=true "
    "rebuilds everything. A result with changed=0 means the index was already fresh — "
    "not an error."
))
def index(full: bool = False, repo: str | None = None) -> str:
    argv = ["index", "--json"]
    if full:
        argv += ["--full"]
    return json.dumps(_run_cli(argv, repo))


@mcp.tool(description=(
    "Export the relationship graph as GraphML and return the written path. An empty graph "
    "means the index has no relationships yet — not an error."
))
def graph(out: str, kind: str | None = None, repo: str | None = None) -> str:
    argv = ["graph", "--out", out, "--json"]
    if kind:
        argv += ["--kind", kind]
    return json.dumps(_run_cli(argv, repo))


# implements: REQ-AGENTTOOL-1, REQ-AGENTTOOL-5, REQ-AGENTTOOL-7, D-PHUSE-36
def serve() -> int:
    # stdio transport of MCP spec 2026-07-28 via the pinned SDK
    mcp.run(transport="stdio")
    return 0
