"""Heading-based chunking of Markdown prose.

Frontmatter (WG29 aspect declaration) is stripped before chunking, so it never
becomes chunk text or alias material.
"""

from __future__ import annotations

import re
from pathlib import Path, PurePosixPath

from .chunker import Chunk, FileResult, _embed_text

MIN_SECTION_CHARS = 200
HEADING_RE = re.compile(r"^(#{1,3})\s+(.+?)\s*$")
# \r?\n is required because the indexer decodes raw bytes: a CRLF checkout
# must strip its frontmatter too, or the aspect text becomes a #top chunk.
FRONTMATTER_RE = re.compile(r"\A---\r?\n.*?\r?\n---\r?\n", re.DOTALL)
ANCHOR_RE = re.compile(r"(?:S|REQ|D)-[A-Z][A-Z0-9]+-\d+")
DEFINITION_RE = re.compile(rf"^({ANCHOR_RE.pattern}):\s+\S")


# implements: REQ-RELATIONSHIPS-7, D-PHUSE-45
def definition_anchor(path: str, signature: str) -> str | None:
    parts = PurePosixPath(path.replace("\\", "/")).parts
    if len(parts) < 3 or parts[0] != "docs" or parts[1] not in ("spec", "design"):
        return None
    heading = HEADING_RE.match(signature)
    if heading is None:
        return None
    definition = DEFINITION_RE.match(heading[2])
    if definition is None:
        return None
    anchor = definition[1]
    directory = "design" if anchor.startswith("D-") else "spec"
    return anchor if parts[1] == directory else None


def _unique(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


# implements: REQ-PROSE-1 to REQ-PROSE-3, REQ-RELATIONSHIPS-5, D-PHUSE-17, D-PHUSE-18, D-PHUSE-20, D-PHUSE-39
def chunk_markdown(path: str, source: str) -> FileResult:
    source = FRONTMATTER_RE.sub("", source)
    lines = source.splitlines()
    sections: list[dict] = []
    stack: list[int] = []
    pre: list[str] = []
    for i, line in enumerate(lines, 1):
        m = HEADING_RE.match(line)
        if m:
            while stack and sections[stack[-1]]["level"] >= len(m.group(1)):
                stack.pop()
            sections.append({
                "level": len(m.group(1)), "title": m.group(2), "start": i,
                "body": [], "parent": stack[-1] if stack else None,
                "end": len(lines),
            })
            stack.append(len(sections) - 1)
        elif sections:
            sections[-1]["body"].append(line)
        else:
            pre.append(line)
    for i, node in enumerate(sections):
        if i + 1 < len(sections):
            node["end"] = sections[i + 1]["start"] - 1

    doc_label = sections[0]["title"] if sections and sections[0]["level"] == 1 else Path(path).stem
    children: dict[int | None, list[int]] = {}
    for i, node in enumerate(sections):
        children.setdefault(node["parent"], []).append(i)

    chunks: list[Chunk] = []
    edges: list[tuple[str, str, str]] = []

    def emit(idx: int, ancestor_titles: list[str], parent_symbol: str | None):
        node = sections[idx]
        own = f"{'#' * node['level']} {node['title']}\n" + "\n".join(node["body"])
        own = own.rstrip()
        title_path = ancestor_titles + [node["title"]]
        symbol = " :: ".join(title_path)
        if ancestor_titles and ancestor_titles[0] == doc_label:
            context_titles = ancestor_titles
        else:
            context_titles = [doc_label] + ancestor_titles
        small = (parent_symbol is not None and len(own) < MIN_SECTION_CHARS
                 and not ANCHOR_RE.search(node["title"]))
        merged_texts: list[str] = []
        aliases: list[str] = []
        child_parent = symbol if not small else parent_symbol
        child_ancestors = title_path if not small else ancestor_titles
        for c in children.get(idx, []):
            csym, ctext, cal = emit(c, child_ancestors, child_parent)
            if csym is None:
                merged_texts.append(ctext)
                aliases.extend(cal)
            elif small:
                edges.append((parent_symbol, csym, "contains"))
            else:
                edges.append((symbol, csym, "contains"))
        text = own if not merged_texts else own + "\n\n" + "\n\n".join(merged_texts)
        aliases = _unique(aliases + ANCHOR_RE.findall(text))
        if small:
            return None, text, aliases
        chunk = Chunk(
            path=path, line_start=node["start"], line_end=node["end"],
            kind="section", symbol=symbol, context=context_titles,
            signature=f"{'#' * node['level']} {node['title']}",
            doc_comment="", text=text, aliases=aliases,
        )
        chunk.embed_text = _embed_text(chunk)
        chunks.append(chunk)
        return symbol, text, aliases

    top_symbol: str | None = None
    pre_text = "\n".join(pre).strip()
    if pre_text:
        top_symbol = f"{path}#top"
        chunk = Chunk(
            path=path, line_start=1, line_end=len(pre), kind="section",
            symbol=top_symbol, context=[doc_label], signature="",
            doc_comment="", text=pre_text, aliases=_unique(ANCHOR_RE.findall(pre_text)),
        )
        chunk.embed_text = _embed_text(chunk)
        chunks.append(chunk)

    for root in children.get(None, []):
        emit(root, [], top_symbol)

    seen = set()
    deduped = []
    for edge in edges:
        if edge not in seen and edge[0] != edge[1]:
            seen.add(edge)
            deduped.append(edge)
    return FileResult(path=path, chunks=chunks, edges=deduped)
