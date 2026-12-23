"""Check spec and design anchors (guardrails WG25, WG27, WG29, WG30).

Anchors are heading prefixes in `docs/spec/*.md` and `docs/design/*.md`:
`## S-<SLUG>-<NN>: Title`, `### REQ-<SLUG>-<NN>: Title`, and the decision
anchor heading from `.spec-driven/profile.yaml`.
`S` and `REQ` use the owning spec file's frontmatter slug; `D` uses the project
identifier from the profile. All anchors share the `<KIND>-<NAME>-<NN>` grammar.

Checks:
- WG25: a heading anchor uses the format `S-<SLUG>-<NN>`, `REQ-<SLUG>-<NN>`,
  or the profile's decision-anchor format; `<NAME>` matches `[A-Z][A-Z0-9]+`;
  `<NN>` is unpadded.
- WG29: a spec file defining `S` or `REQ` anchors and a design file defining
  `D` anchors declare their slug as frontmatter (`slug: <SLUG>`);
  `S`/`REQ` definitions use that slug, `D` definitions use the profile's
  project identifier.
- WG30: `S` and `REQ` definitions exist only in `docs/spec/*.md`.
- WG6/WG23: an anchor is defined at most once.
- WG27: every anchor reference in the scanned documents resolves to a
  defined anchor.
- D-PHUSE-41: the same holds for every anchor mentioned in a text file under
  `src/`, `tests/`, and `scripts/`. A line carrying `phuse-fixture`, and the
  lines between `phuse-fixture: begin` and `phuse-fixture: end`, are exempt;
  they hold deliberately fake anchors.

- D-PHUSE-48: design guardrail rules of `docs/design-writing-guardrail.md`
  Appendix A. Errors: a design file slug without a spec file of that slug; in
  a decision with a `Serves:` line, a missing or misordered field, a `Serves:`
  anchor that is not a requirement, an invalid `Status:`. Warnings: a
  requirement no design text references, a design file over 200 lines, a
  banned word or Latin abbreviation in such a decision.
- D-PHUSE-49: in the three guardrail files, a rule is a line `WG<NN>: `,
  `SWG<NN>: `, or `DWG<NN>: ` (one prefix per file) that stands on its own
  line; numbers run from 1 without gap or duplicate; every rule identifier
  cited anywhere resolves.

- D-PHUSE-52: in such a decision, an optional `Contract:` field sits between
  `Constraint:` and `Alternatives:` and starts with `pre:`, `post:` or `inv:`.
- D-PHUSE-51: `docs/spec/Glossary.md` rows have unique terms in alphabetical
  order, and each row cites a defined anchor.

Exit codes: 0 ok, 2 errors. Warnings do not change the exit code.
"""

import re
import sys

from spec_driven_profile import (
    REPO,
    decision_pattern,
    frontmatter_slug,
    load_profile,
    numbered_lines,
)

PROFILE = load_profile()
DECISION_PATTERN = decision_pattern(PROFILE)

SCAN_GLOBS = ["docs/*.md", "docs/spec/*.md", "docs/design/*.md", "docs/architecture/*.md", "README.md", "AGENTS.md", ".github/copilot-instructions.md"]

CODE_ROOTS = ["src", "tests", "scripts"]

EXEMPT_FROM_REFERENCES = {"docs/anchor-migration-map.md"}

HEADING_RE = re.compile(r"^(#{1,6}) (.+)$")

DEFINITION_RE = re.compile(rf"^((?:S|REQ)-[A-Z][A-Z0-9]+-\d+|{DECISION_PATTERN}): ")
RULE_FILES = {
    "docs/writing-guardrails.md": "WG",
    "docs/spec-writing-guardrails.md": "SWG",
    "docs/design-writing-guardrail.md": "DWG",
}
RULE_DEFINITION_RE = re.compile(r"^((?:WG|SWG|DWG)(\d+)): ")
TOKEN_RE = re.compile(
    rf"\b(?:S-[A-Z][A-Z0-9]+-\d+|REQ-[A-Z][A-Z0-9]+-\d+|{DECISION_PATTERN}|(?:WG|SWG|DWG)\d+)\b"
)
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
        for lineno, line in numbered_lines(text):
            for token in TOKEN_RE.findall(line):
                if token not in anchors:
                    errors.append(f"{path.as_posix()}:{lineno}: dangling reference {token}")
    return errors


# implements: REQ-SCOPE-2, D-PHUSE-49
def collect_rules(path, text, prefix, anchors):
    """Register the rule identifiers of a guardrail file; one rule per line, numbers 1..N."""
    errors = []
    lines = text.splitlines()
    numbers = []
    for index, line in enumerate(lines):
        defined = RULE_DEFINITION_RE.match(line)
        if not defined:
            continue
        rule, number = defined.group(1), int(defined.group(2))
        where = f"{path.as_posix()}:{index + 1}"
        if not rule.startswith(prefix) or rule[len(prefix):].lstrip("0") != str(number):
            errors.append(f"{where}: rule {rule} has the wrong prefix; expected {prefix}<NN>")
            continue
        before = lines[index - 1] if index else ""
        after = lines[index + 1] if index + 1 < len(lines) else ""
        if (before.strip() and not before.startswith("#")) or after.strip():
            errors.append(f"{where}: rule {rule} must stand on its own line")
        if rule in anchors:
            errors.append(f"{where}: duplicate rule {rule}")
            continue
        anchors[rule] = (path, index + 1)
        numbers.append(number)
    missing = sorted(set(range(1, max(numbers, default=0) + 1)) - set(numbers))
    if missing:
        errors.append(f"{path.as_posix()}: rule number gap, missing {prefix}{missing[0]}")
    return errors


def collect_anchors(files):
    anchors = {}
    errors = []
    for path in files:
        if path.parts[0] != "docs" or path.as_posix() in EXEMPT_FROM_REFERENCES:
            continue
        text = (REPO / path).read_text(encoding="utf-8")
        slug = frontmatter_slug(path, text)
        if path.as_posix() in RULE_FILES:
            errors += collect_rules(path, text, RULE_FILES[path.as_posix()], anchors)
        for lineno, line in enumerate(text.splitlines(), start=1):
            heading = HEADING_RE.match(line)
            if not heading:
                continue
            anchor_text = heading.group(2)
            defined = DEFINITION_RE.match(anchor_text)
            if not defined:
                if MALFORMED_RE.match(anchor_text):
                    errors.append(f"{path.as_posix()}:{lineno}: malformed heading anchor: {anchor_text}")
                continue
            if PADDED_RE.match(anchor_text):
                errors.append(f"{path.as_posix()}:{lineno}: malformed heading anchor: {anchor_text}")
                continue
            anchor = defined.group(1)
            kind = anchor.split("-", 1)[0]
            if kind in ("S", "REQ"):
                if path.parts[:2] != ("docs", "spec"):
                    errors.append(
                        f"{path.as_posix()}:{lineno}: {kind} definition outside docs/spec/: {anchor}"
                    )
                    continue
                if slug is None:
                    errors.append(
                        f"{path.as_posix()}:{lineno}: missing frontmatter slug for definition {anchor}"
                    )
                    continue
                if not anchor.startswith(f"{kind}-{slug}-"):
                    errors.append(
                        f"{path.as_posix()}:{lineno}: definition {anchor} does not use "
                        f"frontmatter slug {slug}"
                    )
                    continue
            elif kind == "D" and path.parts[:2] == ("docs", "design") and slug is None:
                errors.append(
                    f"{path.as_posix()}:{lineno}: missing frontmatter slug for definition {anchor}"
                )
                continue
            if anchor in anchors:
                first = anchors[anchor]
                errors.append(
                    f"{path.as_posix()}:{lineno}: duplicate anchor {anchor} "
                    f"(first defined at {first[0].as_posix()}:{first[1]})"
                )
            else:
                anchors[anchor] = (path, lineno)
    return anchors, errors


def collect_references(files, anchors):
    errors = []
    for path in files:
        if path.as_posix() in EXEMPT_FROM_REFERENCES:
            continue
        text = (REPO / path).read_text(encoding="utf-8")
        for lineno, line in enumerate(text.splitlines(), start=1):
            if HEADING_RE.match(line):
                continue
            for token in TOKEN_RE.findall(line):
                if token not in anchors:
                    errors.append(f"{path.as_posix()}:{lineno}: dangling reference {token}")
    return errors


DECISION_HEADING_RE = re.compile(rf"^#{{1,6}} ({DECISION_PATTERN}): ")
FIELD_RE = re.compile(r"^(Serves|Decision|Risk|Constraint|Contract|Alternatives|Status):")
FIELDS = ["Serves", "Decision", "Risk", "Constraint", "Contract", "Alternatives"]
OPTIONAL_FIELDS = {"Contract"}
BANNED_RE = re.compile(
    r"\b(?:might|maybe|probably|somehow|thing|stuff)\b|\betc\.|\be\.g\.|\bi\.e\.|\bvs\.",
    re.IGNORECASE,
)
RANGE_RE = re.compile(r"(REQ-([A-Z][A-Z0-9]+)-(\d+)) to REQ-\2-(\d+)")
REQ_TOKEN_RE = re.compile(r"REQ-[A-Z][A-Z0-9]+-\d+")
DESIGN_MAX_LINES = 200


def decision_sections(text):
    """(anchor, [(lineno, line)]) per decision heading; the body runs to the next heading."""
    sections = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        heading = DECISION_HEADING_RE.match(line)
        if heading:
            sections.append((heading.group(1), []))
        elif HEADING_RE.match(line):
            sections.append((None, []))
        elif sections:
            sections[-1][1].append((lineno, line))
    return [(a, body) for a, body in sections if a]


def check_decision(rel, anchor, body, anchors):
    errors, warnings = [], []
    fields = [(m.group(1), n, ln) for n, ln in body if (m := FIELD_RE.match(ln))]
    if not any(name == "Serves" for name, _, _ in fields):
        return errors, warnings
    where = f"{rel}:{fields[0][1]}: {anchor}"
    names = [name for name, _, _ in fields]
    present = [name for name in names if name != "Status"]
    for name in FIELDS:
        if name not in names and name not in OPTIONAL_FIELDS:
            errors.append(f"{where}: missing field {name}:")
    if present != [f for f in FIELDS if f in names]:
        errors.append(f"{where}: fields out of order")
    for name, lineno, line in ((f[0], f[1], dict(body)[f[1]]) for f in fields):
        value = line.split(":", 1)[1].strip()
        if name == "Serves":
            tokens = REQ_TOKEN_RE.findall(value)
            if not tokens or any(t not in anchors for t in tokens):
                errors.append(f"{rel}:{lineno}: {anchor} Serves: must list resolving REQ anchors")
        if name == "Contract" and not re.match(r"(pre|post|inv):", value):
            errors.append(f"{rel}:{lineno}: {anchor} Contract: must start with pre:, post: or inv:")
        if name == "Status":
            kind, _, rest = value.partition(" ")
            if kind not in ("draft", "active", "superseded"):
                errors.append(f"{rel}:{lineno}: {anchor} invalid Status: {value}")
            elif kind == "superseded" and not re.search(DECISION_PATTERN, rest):
                errors.append(f"{rel}:{lineno}: {anchor} superseded Status: must name a successor")
    for lineno, line in body:
        for match in BANNED_RE.finditer(line):
            warnings.append(f"{rel}:{lineno}: banned word '{match.group(0)}' in {anchor}")
    return errors, warnings


# implements: REQ-SCOPE-2, D-PHUSE-51
def check_glossary(anchors):
    """Glossary rows: unique terms in alphabetical order, each citing a defined anchor."""
    path = REPO / "docs" / "spec" / "Glossary.md"
    if not path.is_file():
        return []
    errors, terms = [], []
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not line.startswith("|") or len(cells) != 3 or cells[0] in ("Term", "---"):
            continue
        where = f"docs/spec/Glossary.md:{lineno}"
        term = cells[0].lower()
        if term in terms:
            errors.append(f"{where}: duplicate term {cells[0]}")
        elif terms and term < terms[-1]:
            errors.append(f"{where}: term {cells[0]} breaks alphabetical order")
        terms.append(term)
        if not any(t in anchors for t in TOKEN_RE.findall(cells[2])):
            errors.append(f"{where}: term {cells[0]} lacks a defining anchor")
    return errors


# implements: REQ-SCOPE-2, D-PHUSE-48
def check_design(anchors):
    errors, warnings = [], []
    spec_slugs = set()
    for path in sorted((REPO / "docs" / "spec").glob("*.md")):
        slug = frontmatter_slug(path.relative_to(REPO), path.read_text(encoding="utf-8"))
        if slug:
            spec_slugs.add(slug)
    referenced = set()
    for path in sorted((REPO / "docs" / "design").glob("*.md")):
        rel = path.relative_to(REPO).as_posix()
        text = path.read_text(encoding="utf-8")
        slug = frontmatter_slug(path.relative_to(REPO), text)
        if path.name != "Design-Index.md" and slug not in spec_slugs:
            errors.append(f"{rel}: design slug {slug} has no spec file with that slug")
        lines = text.count("\n")
        if lines > DESIGN_MAX_LINES:
            warnings.append(f"{rel}: {lines} lines exceed {DESIGN_MAX_LINES}")
        referenced.update(REQ_TOKEN_RE.findall(text))
        for match in RANGE_RE.finditer(text):
            first, name, low, high = match.groups()
            referenced.update(f"REQ-{name}-{n}" for n in range(int(low), int(high) + 1))
        for anchor, body in decision_sections(text):
            found = check_decision(rel, anchor, body, anchors)
            errors += found[0]
            warnings += found[1]
    for anchor in sorted(a for a in anchors if a.startswith("REQ-")):
        if anchor not in referenced:
            warnings.append(f"{anchor} has no design reference")
    return errors, warnings


def main():
    files = scan_files()
    anchors, errors = collect_anchors(files)
    if not anchors:
        errors.append("no anchors found under docs/")
    errors += collect_references(files, anchors)
    errors += collect_code_references(code_files(), anchors)
    design_errors, warnings = check_design(anchors)
    errors += design_errors + check_glossary(anchors)
    for error in errors:
        print(f"error: {error}", file=sys.stderr)
    for warning in warnings:
        print(f"warning: {warning}", file=sys.stderr)
    print(f"{len(anchors)} anchors, {len(errors)} errors, {len(warnings)} warnings")
    return 2 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
