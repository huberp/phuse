"""Check spec and design anchors (guardrails G6.3, G6.5).

Anchors are heading prefixes in `docs/SPEC.md` and `docs/DESIGN.md`:
`## §n Title`, `### REQ-PHUSE-NN: Title`, `## D-PHUSE-NN: Title`.

Checks:
- G6.3: a heading anchor uses the format `REQ-PHUSE-NN`, `D-PHUSE-NN`, or `§n`.
- G1.6/G6.1: an anchor is defined at most once.
- G6.5: every `REQ-PHUSE-NN`, `D-PHUSE-NN`, and bare `§n` reference in the
  scanned documents resolves to a defined anchor. `§n.m`, `D-nn`, and
  `REQ-a-b` forms belong to indexed repositories, not to phuse, and are not
  checked.

Exceptions live in `scripts/anchor-allowlist.txt`, one `<file> <anchor>` per
line, for tokens that cite an indexed repository instead of the phuse spec.

Exit codes: 0 ok, 2 errors.
"""

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

SCAN_GLOBS = ["docs/*.md", "README.md", ".github/copilot-instructions.md"]

HEADING_RE = re.compile(r"^(#{1,6}) (.+)$")
DEFINITION_RE = re.compile(r"^(§\d+|REQ-PHUSE-\d+|D-PHUSE-\d+)(?::? .*)?$")
REQ_D_TOKEN_RE = re.compile(r"\b(REQ-PHUSE-\d+|D-PHUSE-\d+)\b")
SECTION_TOKEN_RE = re.compile(r"§\d+(?![-.\d])")


def scan_files():
    files = []
    for pattern in SCAN_GLOBS:
        files.extend(sorted(REPO.glob(pattern)))
    return [f.relative_to(REPO) for f in files if f.is_file()]


def load_allowlist():
    path = REPO / "scripts" / "anchor-allowlist.txt"
    if not path.exists():
        return set()
    entries = set()
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if line:
            entries.add(tuple(line.split()))
    return entries


def collect_anchors(files):
    anchors = {}
    errors = []
    for path in files:
        if path.parts[0] != "docs":
            continue
        for lineno, line in enumerate(
            path.read_text(encoding="utf-8").splitlines(), start=1
        ):
            heading = HEADING_RE.match(line)
            if not heading:
                continue
            text = heading.group(2)
            if DEFINITION_RE.match(text):
                anchor = DEFINITION_RE.match(text).group(1)
                if anchor in anchors:
                    errors.append(
                        f"{path}:{lineno}: duplicate anchor {anchor} "
                        f"(first defined at {anchors[anchor][0]}:{anchors[anchor][1]})"
                    )
                else:
                    anchors[anchor] = (path, lineno)
            elif re.match(r"^(REQ-PHUSE-\d+|D-PHUSE-\d+|§\d+)", text):
                errors.append(f"{path}:{lineno}: malformed heading anchor: {text}")
    return anchors, errors


def collect_references(files, anchors, allowlist):
    errors = []
    for path in files:
        for lineno, line in enumerate(
            path.read_text(encoding="utf-8").splitlines(), start=1
        ):
            if HEADING_RE.match(line):
                continue
            for token in REQ_D_TOKEN_RE.findall(line) + SECTION_TOKEN_RE.findall(line):
                if token in anchors:
                    continue
                if (str(path), token) in allowlist:
                    continue
                errors.append(f"{path}:{lineno}: dangling reference {token}")
    return errors


def main():
    files = scan_files()
    allowlist = load_allowlist()
    anchors, errors = collect_anchors(files)
    if not anchors:
        errors.append("no anchors found under docs/")
    errors += collect_references(files, anchors, allowlist)
    for error in errors:
        print(f"error: {error}", file=sys.stderr)
    print(f"{len(anchors)} anchors, {len(errors)} errors")
    return 2 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
