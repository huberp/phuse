---
aspect: AGENTTOOL
---

## S-AGENTTOOL-1: Agent tool surface

phuse as a tool for LLM agents. The MCP specification of record is
2026-07-28; its stdio transport is a client-launched subprocess over the
standard streams, not a long-running service.

### REQ-AGENTTOOL-1: MCP server entry

`phuse mcp` MUST run an MCP server exposing the tool surface over the stdio
transport of MCP specification 2026-07-28. The server MUST be delivered in
the optional extra `phuse[mcp]`; a core installation MUST NOT require the
`mcp` dependency.

### REQ-AGENTTOOL-2: Tool surface

The server MUST expose exactly five tools with the CLI as the single
semantics source: `search` (`phuse q`), `symbol` (`phuse sym`), `status`
(`phuse status`), `index` (`phuse index`), and `graph` (`phuse graph`).
Tool parameters MUST map to the corresponding CLI flags; tool results MUST
carry the machine-readable structures of the corresponding `--json` output;
`graph` MUST write the GraphML file and return its path. Exit code 0 MUST
map to a successful result, exit code 1 to an explicit empty/no-hits result,
and exit code 2 to a tool error carrying the CLI's stderr message.

### REQ-AGENTTOOL-3: Index-on-read freshness

`search` and `symbol` MUST run an incremental index refresh before answering
(REQ-INDEXING-1: unchanged files are not re-embedded). An opt-out MUST exist
per invocation (`refresh: false` on the tools, `--no-refresh` on the CLI).
`status` MUST report how many files differ between the working tree and the
current index state (staleness count). This holds for the CLI commands and
the MCP tools alike.

### REQ-AGENTTOOL-4: Honest failures

A no-hits result MUST be distinguishable from an error. The server MUST NOT
mask an error exit (code 2) as an empty result, and MUST NOT report a
no-hits exit (code 1) as a failure.

### REQ-AGENTTOOL-5: Tool descriptions

Every tool description MUST state its purpose, the meaning of `score`
(rank-relative) versus `sim` (absolute cosine, D-PHUSE-32), and that
no-hits means "not found — reformulate or use a different tool". The
descriptions MUST be consistent with [docs/how-it-works.md](../how-it-works.md).

### REQ-AGENTTOOL-6: Client documentation

Server setup for GitHub Copilot, Claude Code, and Mistral Studio MUST be
documented as reference examples in `docs/agent-tool.md`, linked from the
top-level README.

### REQ-AGENTTOOL-7: Client neutrality

The server MUST behave identically for every MCP client. It MUST NOT
detect, identify, or special-case a specific client, harness, or product by
any means, including request inspection, configuration, or environment.
Harness differences MUST be confined to documentation in
`docs/agent-tool.md` (REQ-AGENTTOOL-6); no harness difference MUST reach
code or runtime behavior.
