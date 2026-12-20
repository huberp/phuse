"""Shared chunk model and per-language dispatch."""

from __future__ import annotations

from dataclasses import dataclass, field

LARGE_CHUNK_CHARS = 2000
SMALL_CHUNK_CHARS = 200
PART_CHARS = 1200


@dataclass
class Chunk:
    path: str
    line_start: int
    line_end: int
    kind: str
    symbol: str
    context: list[str]
    signature: str
    doc_comment: str
    text: str
    embed_text: str = field(default="")
    aliases: list[str] = field(default_factory=list)


@dataclass
class FileResult:
    path: str
    chunks: list[Chunk]
    edges: list[tuple[str, str, str]]
    error: str | None = None


def _node_text(node) -> str:
    return node.text.decode("utf-8", errors="replace")


# implements: REQ-CHUNKING-6, D-PHUSE-6
def _line_windows(path: str, source: bytes, window: int = 80) -> list[Chunk]:
    lines = source.decode("utf-8", errors="replace").splitlines()
    chunks = []
    for i in range(0, max(len(lines), 1), window):
        part = lines[i : i + window]
        if not part:
            break
        chunks.append(
            Chunk(
                path=path,
                line_start=i + 1,
                line_end=i + len(part),
                kind="window",
                symbol=f"{path}:{i + 1}",
                context=[],
                signature="",
                doc_comment="",
                text="\n".join(part),
            )
        )
    return chunks


# implements: REQ-CHUNKING-3, D-PHUSE-3
def _embed_text(chunk: Chunk) -> str:
    context_str = " :: ".join(chunk.context)
    parts = []
    if chunk.doc_comment:
        parts.append(chunk.doc_comment)
    if context_str:
        parts.append(context_str)
    if chunk.symbol:
        parts.append(chunk.symbol)
    if chunk.signature:
        parts.append(chunk.signature)
    parts.append(chunk.text)
    return "\n".join(parts)


# implements: REQ-CHUNKING-8, REQ-INDEXING-6, D-PHUSE-25
def chunk_source(path: str, source: bytes) -> FileResult:
    """Parse one source file into symbol chunks plus relationship edges."""
    if path.lower().endswith(".py"):
        from .chunker_python import chunk_python_source

        return chunk_python_source(path, source)
    from .chunker_cpp import chunk_cpp_source

    return chunk_cpp_source(path, source)
