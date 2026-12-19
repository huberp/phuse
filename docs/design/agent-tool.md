---
slug: AGENTTOOL
---

# phuse — Design: Agent Tool

Design decisions for the S-AGENTTOOL-1 aspect. Every decision carries a
stable anchor (`D-PHUSE-NN`) as its own heading. Anchors are never
renumbered or reused. The decision index lives in [Design-Index.md](Design-Index.md).

## D-PHUSE-34: The MCP server executes the CLI in a subprocess per tool call

Each tool call maps to a CLI argv and runs `phuse <command> --json ...` as a
subprocess; the server captures stdout, stderr, and the exit code. This
enforces REQ-AGENTTOOL-2 mechanically: the CLI is the single semantics
source, so a tool handler cannot diverge from CLI behavior. The price is a
model load per call (~0.3–1 s); agent tool calls tolerate this latency.
Risk: a handler that computes a result itself instead of shelling out
reintroduces semantic duplication. Handlers MUST only build argv, run the
subprocess, and map the outcome; any other logic in a handler is a design
violation (DWG1.3). Handlers hold no client context beyond the call
arguments; client neutrality (REQ-AGENTTOOL-7) is a structural property of
this shape, not an added check. The server module imports the `mcp` SDK only; the CLI
path imports neither the server nor the SDK. Exit mapping per
REQ-AGENTTOOL-4: exit 0 returns the parsed `--json` body as a successful
result; exit 1 returns the parsed `--json` body (empty results) as a
successful result marked as no-hits; exit 2 returns a tool error carrying
the CLI's stderr text. Tool-to-argv mapping (implementation latitude on
flag spellings, DWG1.5):

| Tool | argv shape |
| --- | --- |
| `search` | `q <query> -k <k> [--kind <kind>] [--json] [--no-refresh]` |
| `symbol` | `sym <name> [--json] [--no-refresh]` |
| `status` | `status [--json]` |
| `index` | `index [--full]` |
| `graph` | `graph <out> [--kinds <kinds>]` |

Every tool accepts an optional `repo` parameter; the server resolves it to
the subprocess working directory, defaulting to the server's own cwd. The
client launches `phuse mcp` with the project directory as cwd, so the
default covers the common case without a parameter.

## D-PHUSE-35: Staleness walk without embedding; refresh reuses the incremental index path

The staleness count for `status` is computed by a walk that hashes only:
for every file recorded in the store's `files` table, compare the current
working-tree sha256 against the stored value; count the files that differ
plus the recorded files missing from the tree. The walk never loads the
embedder, so `status` stays fast and model-free (REQ-AGENTTOOL-3). The
refresh on `search` and `symbol` reuses the existing incremental index path
(D-PHUSE-24): hash comparison selects changed files, unchanged files are
not re-embedded (REQ-INDEXING-1). `refresh: false` / `--no-refresh` skips
that walk entirely; the answer is then computed against the index as it
stands. Risk: an agent reads stale results after an opt-out without
knowing. Mitigation: the no-refresh result carries the staleness count
alongside the results, so the caller can judge freshness itself
(implementation latitude on the exact field name, DWG1.5).

## D-PHUSE-36: `phuse[mcp]` pins the SDK line for specification 2026-07-28

The extra `phuse[mcp]` adds the official Python SDK (`mcp`, FastMCP) with a
version constraint that selects the line implementing MCP specification
2026-07-28; the exact pin is set in the implementation PR against the SDK
release then current (REQ-AGENTTOOL-1). The specification of record stays
2026-07-28 (S-AGENTTOOL-1); a future specification bump is a spec change
with its own decision, never a silent dependency bump. The SDK speaks the
standard protocol equally with every client; the server adds nothing on
top, so REQ-AGENTTOOL-7 holds at the protocol layer. Risk: a dependency
bump drags in protocol behavior changes that the tool surface was never
reviewed against. Mitigation: the pin is a bounded range in the extra, and
the drift check treats the pin and the specification date in
`docs/spec/agent-tool.md` as one pair — changing either without the other
is drift. A core installation MUST NOT require the `mcp` dependency: the
import lives inside the server module, which only `phuse mcp` loads.
