"""Check spec and design anchors (guardrails WG25, WG27, WG29, WG30).

Anchors are heading prefixes in `docs/spec/*.md` and `docs/design/*.md`:
`## S-<ASPECT>-<NN>: Title`, `### REQ-<ASPECT>-<NN>: Title`, and
`## D-<PROJECT>-<NN>: Title` with `project_id` from `.spec-driven/profile.yaml`.
`S` and `REQ` use the owning spec file's frontmatter aspect; `D` uses the project
identifier (D-PHUSE-60). All anchors share the `<KIND>-<NAME>-<NN>` grammar.

Checks:
- WG25: a heading anchor uses the format `S-<ASPECT>-<NN>`, `REQ-<ASPECT>-<NN>`,
  or `D-<PROJECT>-<NN>`; `<NAME>` matches `[A-Z][A-Z0-9]+`; `<NN>` is unpadded.
- WG29: a spec file defining `S` or `REQ` anchors and a design file defining
  `D` anchors declare their aspect as frontmatter (`aspect: <ASPECT>`);
  `S`/`REQ` definitions use that aspect, `D` definitions use the project
  identifier.
- WG30: `S` and `REQ` definitions exist only in `docs/spec/*.md`.
- WG6/WG23: an anchor is defined at most once.
- WG27: every anchor reference in the scanned documents resolves to a
  defined anchor.
- D-PHUSE-41: the same holds for every anchor mentioned in a text file under
  `src/`, `tests/`, and `scripts/`. A line carrying `phuse-fixture`, and the
  lines between `phuse-fixture: begin` and `phuse-fixture: end`, are exempt;
  they hold deliberately fake anchors.

- D-PHUSE-48: design guardrail rules of `docs/design-writing-guardrail.md`
  Appendix A. Errors: a design file aspect without a spec file of that aspect;
  a design file aspect that differs from the aspect of its Design-Index spec
  section, or a design file without a Design-Index files row (D-PHUSE-60); in
  a decision with a `Serves:` line, a missing or misordered field, a `Serves:`
  anchor that is not a requirement, an invalid `Status:`. Warnings: a
  requirement no design text references, a design file over 200 lines, a
  banned word or Latin abbreviation in such a decision.
- D-PHUSE-49: in the three guardrail files, a rule is a line `WG<NN>: `,
  `SWG<NN>: `, or `DWG<NN>: ` (one prefix per file) that stands on its own
  line; numbers run from 1 without gap or duplicate; every rule identifier
  cited anywhere resolves.

- D-PHUSE-52: in such a decision, an optional `Contract:` field sits between
  `Constraint:` and `RejectedAlternatives:` and starts with `pre:`, `post:` or `inv:`.
- D-PHUSE-51: `docs/spec/Glossary.md` rows have unique terms in alphabetical
  order, and each row cites a defined anchor.

Exit codes: 0 ok, 2 errors. Warnings do not change the exit code.
"""

import re
import sys
from pathlib import PurePosixPath

from spec_driven_common import (
    ANCHOR_CODE_ROOTS,
    ASPECT_PATTERN,
    BANNED_ABBREVIATIONS,
    BANNED_WORDS,
    CONTRACT_PREFIXES,
    DECISION_FIELDS,
    DECISION_STATUSES,
    DESIGN_DIR,
    DESIGN_FILES_ROW_RE,
    DESIGN_INDEX,
    DESIGN_INDEX_NAME,
    DESIGN_MAX_LINES,
    DOCS_DIR,
    EGG_INFO_SUFFIX,
    EXEMPT_FROM_REFERENCES,
    GLOSSARY,
    MARKDOWN_GLOB,
    OPTIONAL_FIELDS,
    PYTHON_CACHE_DIR,
    REPO,
    REQ_PATTERN,
    REQ_PREFIX_PATTERN,
    REQ_TOKEN_RE,
    RULE_FILES,
    SECTION_PATTERN,
    SPEC_DIR,
    anchor_scan_globs,
)
from spec_driven_profile import DECISION_PATTERN, frontmatter_aspect, numbered_lines

# Regular expressions for parsing headings, definitions, rules, and tokens.
HEADING_RE = re.compile(r"^(#{1,6}) (.+)$")
DEFINITION_RE = re.compile(rf"^({SECTION_PATTERN}|{REQ_PATTERN}|{DECISION_PATTERN}): ")
RULE_PREFIX_PATTERN = "|".join(RULE_FILES.values())
RULE_DEFINITION_RE = re.compile(rf"^((?:{RULE_PREFIX_PATTERN})(\d+)): ")
TOKEN_RE = re.compile(
    rf"\b(?:{SECTION_PATTERN}|{REQ_PATTERN}|{DECISION_PATTERN}|(?:{RULE_PREFIX_PATTERN})\d+)\b"
)
MALFORMED_RE = re.compile(r"^(?:S|REQ|D)-[A-Za-z][A-Za-z0-9]*-\d+")
PADDED_RE = re.compile(rf"^(?:S|REQ|D)-{ASPECT_PATTERN}-0\d")


def scan_files():
    files = []
    for pattern in anchor_scan_globs():
        files.extend(sorted(REPO.glob(pattern)))
    return [f.relative_to(REPO) for f in files if f.is_file()]


def code_files():
    files = []
    for root in ANCHOR_CODE_ROOTS:
        base = REPO / root
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            if path.is_file() and PYTHON_CACHE_DIR not in path.parts and EGG_INFO_SUFFIX not in str(path):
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
        if not path.is_relative_to(DOCS_DIR) or path.as_posix() in EXEMPT_FROM_REFERENCES:
            continue
        text = (REPO / path).read_text(encoding="utf-8")
        aspect = frontmatter_aspect(path, text)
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
                if not path.is_relative_to(SPEC_DIR):
                    errors.append(
                        f"{path.as_posix()}:{lineno}: {kind} definition outside {SPEC_DIR}/: {anchor}"
                    )
                    continue
                if aspect is None:
                    errors.append(
                        f"{path.as_posix()}:{lineno}: missing frontmatter aspect for definition {anchor}"
                    )
                    continue
                if not anchor.startswith(f"{kind}-{aspect}-"):
                    errors.append(
                        f"{path.as_posix()}:{lineno}: definition {anchor} does not use "
                        f"frontmatter aspect {aspect}"
                    )
                    continue
            elif kind == "D" and path.is_relative_to(DESIGN_DIR) and aspect is None:
                errors.append(
                    f"{path.as_posix()}:{lineno}: missing frontmatter aspect for definition {anchor}"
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
FIELD_RE = re.compile(rf"^({'|'.join(DECISION_FIELDS)}|Status):")
BANNED_RE = re.compile(
    rf"\b(?:{'|'.join(BANNED_WORDS)})\b"
    rf"|\b(?:{'|'.join(map(re.escape, BANNED_ABBREVIATIONS))})",
    re.IGNORECASE,
)
RANGE_RE = re.compile(rf"({REQ_PREFIX_PATTERN})-(\d+) to \1-(\d+)")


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
    for name in DECISION_FIELDS:
        if name not in names and name not in OPTIONAL_FIELDS:
            errors.append(f"{where}: missing field {name}:")
    if present != [f for f in DECISION_FIELDS if f in names]:
        errors.append(f"{where}: fields out of order")
    for name, lineno, line in ((f[0], f[1], dict(body)[f[1]]) for f in fields):
        value = line.split(":", 1)[1].strip()
        if name == "Serves":
            tokens = REQ_TOKEN_RE.findall(value)
            if not tokens or any(t not in anchors for t in tokens):
                errors.append(f"{rel}:{lineno}: {anchor} Serves: must list resolving REQ anchors")
        if name == "Contract" and not value.startswith(CONTRACT_PREFIXES):
            prefixes = ", ".join(CONTRACT_PREFIXES[:-1]) + " or " + CONTRACT_PREFIXES[-1]
            errors.append(f"{rel}:{lineno}: {anchor} Contract: must start with {prefixes}")
        if name == "Status":
            kind, _, rest = value.partition(" ")
            if kind not in DECISION_STATUSES:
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
    path = REPO / GLOSSARY
    if not path.is_file():
        return []
    errors, terms = [], []
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not line.startswith("|") or len(cells) != 3 or cells[0] in ("Term", "---"):
            continue
        where = f"{GLOSSARY}:{lineno}"
        term = cells[0].lower()
        if term in terms:
            errors.append(f"{where}: duplicate term {cells[0]}")
        elif terms and term < terms[-1]:
            errors.append(f"{where}: term {cells[0]} breaks alphabetical order")
        terms.append(term)
        if not any(t in anchors for t in TOKEN_RE.findall(cells[2])):
            errors.append(f"{where}: term {cells[0]} lacks a defining anchor")
    return errors


# implements: REQ-SCOPE-2, D-PHUSE-60
def design_index_sections():
    """Design file name -> spec section of its Design-Index files row, or None without an index."""
    index = REPO / DESIGN_INDEX
    if not index.is_file():
        return None
    return {
        PurePosixPath(link).name: section
        for link, section in DESIGN_FILES_ROW_RE.findall(index.read_text(encoding="utf-8"))
    }


# implements: REQ-SCOPE-2, D-PHUSE-48, D-PHUSE-60
def check_design(anchors):
    errors, warnings = [], []
    spec_aspects = set()
    for path in sorted((REPO / SPEC_DIR).glob(MARKDOWN_GLOB)):
        aspect = frontmatter_aspect(path.relative_to(REPO), path.read_text(encoding="utf-8"))
        if aspect:
            spec_aspects.add(aspect)
    index_sections = design_index_sections()
    referenced = set()
    for path in sorted((REPO / DESIGN_DIR).glob(MARKDOWN_GLOB)):
        rel = path.relative_to(REPO).as_posix()
        text = path.read_text(encoding="utf-8")
        aspect = frontmatter_aspect(path.relative_to(REPO), text)
        if path.name != DESIGN_INDEX_NAME:
            if aspect not in spec_aspects:
                errors.append(f"{rel}: design aspect {aspect} has no spec file with that aspect")
            if index_sections is not None:
                section = index_sections.get(path.name)
                if section is None:
                    errors.append(f"{rel}: no files row in {DESIGN_INDEX}")
                elif section.split("-")[1] != aspect:
                    errors.append(
                        f"{rel}: design aspect {aspect} differs from Design-Index section {section}"
                    )
        lines = text.count("\n")
        if lines > DESIGN_MAX_LINES:
            warnings.append(f"{rel}: {lines} lines exceed {DESIGN_MAX_LINES}")
        referenced.update(REQ_TOKEN_RE.findall(text))
        for prefix, low, high in RANGE_RE.findall(text):
            referenced.update(f"{prefix}-{n}" for n in range(int(low), int(high) + 1))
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
        errors.append(f"no anchors found under {DOCS_DIR}/")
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
