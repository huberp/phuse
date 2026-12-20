"""Report requirement and decision coverage by code (D-PHUSE-44).

Code binds to the spec and design with a comment directly above a definition:
`implements: REQ-<SLUG>-<NN>, D-PHUSE-<NN>` after any comment opener, with
decorator lines allowed between comment and definition. An item may be a range
`REQ-<SLUG>-<A> to REQ-<SLUG>-<B>`. The report is JSON on stdout:

- `requirements`: spec requirements no `implements:` comment names, excluding
  test-matrix rows with status `n/t`.
- `decisions`: decisions no `implements:` comment names.
- `decision_without_requirement`: a definition that implements a decision but
  none of the requirements in that decision's Design-Index row.
- `errors`: malformed `implements:` comments.

The report never fails the build: exit 0 always.
"""

import json
import re
import sys

from check_drift import (
    COMMENT_START_RE,
    DECISION_PATTERN,
    PROFILE,
    collect,
    matrix_rows,
    read,
)
from spec_driven_profile import REPO

CODE_ROOTS = ["src", "scripts"]
CODE_DEFINITION_RE = re.compile(PROFILE["code_definition"])
IMPLEMENTS_RE = re.compile(r"^\s*(?:#|//|/\*|\*)\s*implements:\s*(.*?)\s*(?:\*/)?\s*$")
ANCHOR_RE = re.compile(rf"(REQ-[A-Z][A-Z0-9]+)-(\d+)|({DECISION_PATTERN})")
ITEM_RE = re.compile(rf"(?:REQ-[A-Z][A-Z0-9]+-\d+|{DECISION_PATTERN})")
RANGE_RE = re.compile(r"(REQ-[A-Z][A-Z0-9]+)-(\d+) to (REQ-[A-Z][A-Z0-9]+)-(\d+)")
INDEX_ROW_RE = re.compile(rf"^\| ({DECISION_PATTERN}) \|.*\| ([^|]*) \|$", re.M)


def expand_requirements(text):
    """Every REQ anchor in `text`, with `REQ-X-1 to REQ-X-3` ranges expanded."""
    found = set()
    for prefix, start, other, end in RANGE_RE.findall(text):
        if prefix == other:
            found.update(f"{prefix}-{n}" for n in range(int(start), int(end) + 1))
    for match in re.finditer(r"REQ-[A-Z][A-Z0-9]+-\d+", text):
        found.add(match.group(0))
    return found


def design_index_requirements(text):
    return {
        decision: expand_requirements(cell) for decision, cell in INDEX_ROW_RE.findall(text)
    }


def parse_items(content):
    """Anchors of one `implements:` comment, or the offending item."""
    anchors = set()
    for item in (part.strip() for part in content.split(",")):
        if ITEM_RE.fullmatch(item):
            anchors.add(item)
        elif RANGE_RE.fullmatch(item) and expand_requirements(item):
            anchors |= expand_requirements(item)
        else:
            return anchors, item
    return anchors, None


# implements: REQ-SCOPE-2, D-PHUSE-44
def collect_implements(files):
    """List each definition with the anchors of the `implements:` comments above it."""
    definitions = []
    errors = []
    for path, text in files.items():
        pending = []
        for lineno, line in enumerate(text.splitlines(), start=1):
            marker = IMPLEMENTS_RE.match(line)
            if marker:
                pending.append((lineno, marker.group(1)))
                continue
            if COMMENT_START_RE.match(line) or line.lstrip().startswith("@"):
                continue
            definition = CODE_DEFINITION_RE.match(line)
            if definition and pending:
                groups = definition.groupdict()
                name = groups["py"] or groups["type"] or groups["fn"]
                anchors = set()
                for item_line, content in pending:
                    found, bad = parse_items(content)
                    anchors |= found
                    if bad is not None:
                        errors.append(
                            f"{path}:{item_line}: `implements:` lists {bad!r}; only REQ "
                            "and decision anchors are allowed"
                        )
                definitions.append(
                    {"path": path, "name": name, "line": lineno, "anchors": anchors}
                )
            else:
                for item_line, _ in pending:
                    errors.append(
                        f"{path}:{item_line}: `implements:` comment not above a definition"
                    )
            pending = []
        for item_line, _ in pending:
            errors.append(f"{path}:{item_line}: `implements:` comment not above a definition")
    return definitions, errors


def build_report(definitions, req_ids, not_testable, decision_reqs):
    cited = set().union(*(d["anchors"] for d in definitions)) if definitions else set()
    required = req_ids - not_testable
    req_gaps = sorted(required - cited)
    decision_gaps = sorted(set(decision_reqs) - cited)
    direction = []
    for definition in definitions:
        reqs = {a for a in definition["anchors"] if a.startswith("REQ-")}
        for decision in sorted(a for a in definition["anchors"] if not a.startswith("REQ-")):
            expected = decision_reqs.get(decision, set())
            if expected and not reqs & expected:
                direction.append(
                    {
                        "definition": f"{definition['path']}:{definition['name']}",
                        "line": definition["line"],
                        "decision": decision,
                        "expected": sorted(expected),
                    }
                )
    return {
        "requirements": {
            "total": len(required),
            "implemented": len(required) - len(req_gaps),
            "gaps": req_gaps,
        },
        "decisions": {
            "total": len(decision_reqs),
            "implemented": len(decision_reqs) - len(decision_gaps),
            "gaps": decision_gaps,
        },
        "decision_without_requirement": direction,
        "errors": [],
    }


def code_files():
    files = {}
    for root in CODE_ROOTS:
        for path in sorted((REPO / root).rglob("*")):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            try:
                files[str(path.relative_to(REPO))] = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
    return files


def main():
    req_defs, _s_defs, _owning, d_defs, _errors = collect()
    definitions, errors = collect_implements(code_files())
    not_testable = {row[0] for row in matrix_rows() if row[5].startswith("n/t")}
    decision_reqs = design_index_requirements(read("docs/design/Design-Index.md"))
    decision_reqs = {d: decision_reqs.get(d, set()) for d in d_defs}
    report = build_report(definitions, set(req_defs), not_testable, decision_reqs)
    report["errors"] = errors
    json.dump(report, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
