"""`implements:` / `tests:` comments as code-to-spec edges (D-PHUSE-45)."""
import re

from .chunker import Chunk
from .prose import ANCHOR_RE

CITATION_RE = re.compile(r"^\s*(?:#|//|/\*|\*)\s*(implements|tests):\s*(.*?)\s*(?:\*/)?\s*$")
COMMENT_RE = re.compile(r"^\s*(?:#|//|/\*|\*)")
RANGE_RE = re.compile(r"(REQ-[A-Z][A-Z0-9]+)-(\d+) to (REQ-[A-Z][A-Z0-9]+)-(\d+)")
CITATION_RELS = ("implements", "tests")
SERVES_REL = "serves"
ANCHOR_RELS = CITATION_RELS + (SERVES_REL,)
DESIGN_INDEX = "docs/design/Design-Index.md"
DECISION_ROW_RE = re.compile(r"^\|\s*(D-[A-Z][A-Z0-9]+-\d+)\s*\|(.*)\|\s*$")
CELL_SPLIT_RE = re.compile(r"(?<!\\)\|")
FIXTURE_MARK = "phuse-fixture"


def is_citation_line(line: str) -> bool:
    return CITATION_RE.match(line) is not None


def strip_citation_lines(comment: str) -> str:
    return "\n".join(ln for ln in comment.split("\n") if not is_citation_line(ln))


def _anchors(content: str) -> list[str]:
    found = list(ANCHOR_RE.findall(content))
    for prefix, start, other, end in RANGE_RE.findall(content):
        if prefix == other:
            found.extend(f"{prefix}-{n}" for n in range(int(start), int(end) + 1))
    return list(dict.fromkeys(found))


def _owner(chunks: list[Chunk], line: int) -> Chunk | None:
    inside = [c for c in chunks if c.line_start <= line <= c.line_end and c.symbol]
    return min(inside, key=lambda c: c.line_end - c.line_start) if inside else None


# implements: REQ-RELATIONSHIPS-7, REQ-RELATIONSHIPS-8, D-PHUSE-45
def citation_edges(text: str, chunks: list[Chunk]) -> list[tuple[str, str, str]]:
    """(symbol, anchor, rel) for each citation comment block, bound to the
    first non-comment line below it (decorator lines are skipped)."""
    edges: list[tuple[str, str, str]] = []
    pending: list[tuple[str, str]] = []
    in_fixture = False
    for lineno, line in enumerate(text.splitlines(), start=1):
        if FIXTURE_MARK in line:
            if COMMENT_RE.match(line):
                if f"{FIXTURE_MARK}: begin" in line:
                    in_fixture = True
                elif f"{FIXTURE_MARK}: end" in line:
                    in_fixture = False
            continue
        if in_fixture:
            continue
        match = CITATION_RE.match(line)
        if match:
            pending.append((match.group(1), match.group(2)))
            continue
        if not pending or COMMENT_RE.match(line) or line.lstrip().startswith("@"):
            continue
        owner = _owner(chunks, lineno) if line.strip() else None
        if owner is not None:
            for rel, content in pending:
                edges.extend((owner.symbol, a, rel) for a in _anchors(content))
        pending = []
    return list(dict.fromkeys(edges))


# implements: REQ-RELATIONSHIPS-9, D-PHUSE-58
def serves_edges(text: str) -> list[tuple[str, str, str]]:
    """(decision, requirement, "serves") for each requirement in the last cell
    of a Design-Index decision row; ranges expand."""
    edges: list[tuple[str, str, str]] = []
    for line in text.splitlines():
        row = DECISION_ROW_RE.match(line.strip())
        if row is None:
            continue
        served = CELL_SPLIT_RE.split(row[2])[-1]
        edges.extend((row[1], a, SERVES_REL) for a in _anchors(served) if a.startswith("REQ-"))
    return list(dict.fromkeys(edges))
