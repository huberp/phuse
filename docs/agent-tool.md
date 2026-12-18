# phuse as an agent tool (MCP)

phuse ships an MCP server (`phuse mcp`, extra `phuse[mcp]`) that exposes five
tools over the stdio transport of MCP specification 2026-07-28:
`search` (semantic + full-text search), `symbol` (symbol and spec-anchor
lookup), `status` (index statistics and staleness count), `index`
(incremental indexing), and `graph` (GraphML export). The server executes
the phuse CLI per tool call, so tool behavior and CLI behavior are the same
by construction.

Setup pattern for every client:

1. Install the extra: `pip install 'phuse[mcp]'` (or `pip install -e '.[mcp]'`
   from a checkout).
2. Point the client at the command `phuse mcp` with the target repository as
   the working directory.
3. First tool use indexes the repository incrementally; later calls only
   re-embed changed files. `refresh: false` skips the refresh for a call and
   returns the staleness count with the result.

## GitHub Copilot (VS Code)

`.vscode/mcp.json` in the repository:

```json
{
  "servers": {
    "phuse": {
      "command": "phuse",
      "args": ["mcp"]
    }
  }
}
```

VS Code launches the server with the workspace folder as the working
directory, which is what the server expects.

## Claude Code

Either the CLI:

```bash
claude mcp add phuse -- phuse mcp
```

or `.mcp.json` in the repository root:

```json
{
  "mcpServers": {
    "phuse": {
      "command": "phuse",
      "args": ["mcp"]
    }
  }
}
```

Run Claude Code from the repository root so the server's working directory
is the project.

## Mistral Studio

Add an MCP connector of transport type `stdio` in the workspace settings:

```json
{
  "type": "stdio",
  "command": "phuse",
  "args": ["mcp"]
}
```

Set the connector's working directory to the repository the agent should
search; if a client cannot set it, pass the repository explicitly via the
tools' `repo` parameter.

## Tool semantics for agents

- `score` is rank-relative; `sim` is the absolute cosine similarity. Judge
  result strength by `sim`, never by `score=1.0`.
- No-hits means "not found — reformulate or use a different tool"; it is a
  result, not an error. Errors carry the CLI's stderr message.
- The background is explained for end users in
  [docs/how-it-works.md](how-it-works.md).
