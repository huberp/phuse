"""Check spec and design anchors (guardrails G6.3, G6.5, G6.7, G6.8).

Anchors are heading prefixes in `docs/spec/*.md` and `docs/design/*.md`:
`## S-<SLUG>-<NN>: Title`, `### REQ-<SLUG>-<NN>: Title`, and the decision
anchor heading from `.spec-driven/profile.yaml`.
`S` and `REQ` use the owning spec file's frontmatter slug; `D` uses the project
identifier from the profile. All anchors share the `<KIND>-<NAME>-<NN>` grammar.

Checks:
- G6.3: a heading anchor uses the format `S-<SLUG>-<NN>`, `REQ-<SLUG>-<NN>`,
  or the profile's decision-anchor format; `<NAME>` matches `[A-Z][A-Z0-9]+`;
  `<NN>` is unpadded.
- G6.7: a spec file defining `S` or `REQ` anchors and a design file defining
  `D` anchors declare their slug as frontmatter (`slug: <SLUG>`);
  `S`/`REQ` definitions use that slug, `D` definitions use the profile's
  project identifier.
- G6.8: `S` and `REQ` definitions exist only in `docs/spec/*.md`.
- G1.6/G6.1: an anchor is defined at most once.
- G6.5: every anchor reference in the scanned documents resolves to a
  defined anchor.
- D-PHUSE-41: the same holds for every anchor mentioned in a text file under
  `src/`, `tests/`, and `scripts/`. A line carrying `phuse-fixture`, and the
  lines between `phuse-fixture: begin` and `phuse-fixture: end`, are exempt;
  they hold deliberately fake anchors.

Exit codes: 0 ok, 2 errors.
"""

import re
import sys

from spec_driven_profile import (
    REPO,
    decision_pattern,
    frontmatter_slug,
    load_profile,
)

PROFILE = load_profile()
DECISION_PATTERN = decision_pattern(PROFILE)

SCAN_GLOBS = ["docs/*.md", "docs/spec/*.md", "docs/design/*.md", "docs/architecture/*.md", "README.md", "AGENTS.md", ".github/copilot-instructions.md"]

CODE_ROOTS = ["src", "tests", "scripts"]
FIXTURE_MARK = "phuse-fixture"
FIXTURE_BEGIN = "phuse-fixture: begin"
FIXTURE_END = "phuse-fixture: end"

EXEMPT_FROM_REFERENCES = {"docs/anchor-migration-map.md"}

HEADING_RE = re.compile(r"^(#{1,6}) (.+)$")

DEFINITION_RE = re.compile(rf"^((?:S|REQ)-[A-Z][A-Z0-9]+-\d+|{DECISION_PATTERN}): ")
TOKEN_RE = re.compile(rf"\b(?:S-[A-Z][A-Z0-9]+-\d+|REQ-[A-Z][A-Z0-9]+-\d+|{DECISION_PATTERN})\b")
MALFORMED_RE = re.compile(r"^(?:S|REQ|D)-[A-Za-z][A-Za-z0-9]*-\d+")
PADDED_RE = re.compile(r"^(?:S|REQ|D)-[A-Z][A-Z0-9]+-0\d")


def scan_files():
    files = []
    for pattern in SCAN_GLOBS:
        files.extend(sorted(REPO.glob(pattern)))
    return [f.relative_to(REPO) for f in files if f.is_file()]


def code_files():
    files = []
    for root in CODE_ROOTS:
        base = REPO / root
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts and ".egg-info" not in str(path):
                files.append(path.relative_to(REPO))
    return files


# implements: REQ-SCOPE-2, D-PHUSE-41
def collect_code_references(files, anchors):
    errors = []
    for path in files:
        try:
            text = (REPO / path).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        in_fixture = False
        for lineno, line in enumerate(text.splitlines(), start=1):
            comment = line.strip().startswith("#")
            if comment and FIXTURE_BEGIN in line:
                in_fixture = True
                continue
            if comment and FIXTURE_END in line:
                in_fixture = False
                continue
            if in_fixture or FIXTURE_MARK in line:
                continue
            for token in TOKEN_RE.findall(line):
                if token not in anchors:
                    errors.append(f"{path}:{lineno}: dangling reference {token}")
    return errors


def collect_anchors(files):
    anchors = {}
    errors = []
    for path in files:
        if path.parts[0] != "docs" or str(path) in EXEMPT_FROM_REFERENCES:
            continue
        text = (REPO / path).read_text(encoding="utf-8")
        slug = frontmatter_slug(path, text)
        for lineno, line in enumerate(text.splitlines(), start=1):
            heading = HEADING_RE.match(line)
            if not heading:
                continue
            anchor_text = heading.group(2)
            defined = DEFINITION_RE.match(anchor_text)
            if not defined:
                if MALFORMED_RE.match(anchor_text):
                    errors.append(f"{path}:{lineno}: malformed heading anchor: {anchor_text}")
                continue
            if PADDED_RE.match(anchor_text):
                errors.append(f"{path}:{lineno}: malformed heading anchor: {anchor_text}")
                continue
            anchor = defined.group(1)
            kind = anchor.split("-", 1)[0]
            if kind in ("S", "REQ"):
                if path.parts[:2] != ("docs", "spec"):
                    errors.append(
                        f"{path}:{lineno}: {kind} definition outside docs/spec/: {anchor}"
                    )
                    continue
                if slug is None:
                    errors.append(
                        f"{path}:{lineno}: missing frontmatter slug for definition {anchor}"
                    )
                    continue
                if not anchor.startswith(f"{kind}-{slug}-"):
                    errors.append(
                        f"{path}:{lineno}: definition {anchor} does not use "
                        f"frontmatter slug {slug}"
                    )
                    continue
            elif kind == "D" and path.parts[:2] == ("docs", "design") and slug is None:
                errors.append(
                    f"{path}:{lineno}: missing frontmatter slug for definition {anchor}"
                )
                continue
            if anchor in anchors:
                first = anchors[anchor]
                errors.append(
                    f"{path}:{lineno}: duplicate anchor {anchor} "
                    f"(first defined at {first[0]}:{first[1]})"
                )
            else:
                anchors[anchor] = (path, lineno)
    return anchors, errors


def collect_references(files, anchors):
    errors = []
    for path in files:
        if str(path) in EXEMPT_FROM_REFERENCES:
            continue
        text = (REPO / path).read_text(encoding="utf-8")
        for lineno, line in enumerate(text.splitlines(), start=1):
            if HEADING_RE.match(line):
                continue
            for token in TOKEN_RE.findall(line):
                if token not in anchors:
                    errors.append(f"{path}:{lineno}: dangling reference {token}")
    return errors


def main():
    files = scan_files()
    anchors, errors = collect_anchors(files)
    if not anchors:
        errors.append("no anchors found under docs/")
    errors += collect_references(files, anchors)
    errors += collect_code_references(code_files(), anchors)
    for error in errors:
        print(f"error: {error}", file=sys.stderr)
    print(f"{len(anchors)} anchors, {len(errors)} errors")
    return 2 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
