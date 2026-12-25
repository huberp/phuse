"""Check spec, test-matrix, and test drift.

Enforces cross-document consistency that the anchor check cannot see:

- Every test-matrix row ID is a defined `REQ-<ASPECT>-<NN>` anchor.
- Every `REQ-<ASPECT>-<NN>` definition in `docs/spec/` has a test-matrix row.
- Every row's Section cell is the owning spec section of that row's requirement.
- No row has status `todo` (D-PHUSE-40).
- Every row's REQ range in the `docs/spec/Spec-Index.md` section table equals
  the requirement count of the owning spec file (D-PHUSE-40).
- Every test named by a `done` row carries a `tests:` comment naming that row's
  REQ, and every REQ in a `tests:` comment has that test in its row; a
  `tests:` comment lists only REQ and decision anchors and sits directly above
  a test definition (D-PHUSE-43).
- Every row with status `done` names at least one test function that exists in
  `tests/`.
- Every `S`/`REQ` definition uses its spec file's frontmatter aspect, and every
  design file with decision definitions declares a frontmatter aspect.
- Every decision-anchor definition in `docs/design/` appears in the
  `docs/design/Design-Index.md` decision index.
- Every `S-<ASPECT>-<NN>` definition in `docs/spec/` appears in the
  `docs/spec/Spec-Index.md` section index.
- Every spec section in the `docs/design/Design-Index.md` files table is defined.
- Every local inline Markdown link points to an existing file.

Exit codes: 0 ok, 2 errors.
"""

import re
import sys
from urllib.parse import unquote, urlparse

from spec_driven_common import (
    COMMENT_START_RE,
    DESIGN_DIR,
    DESIGN_FILES_ROW_RE,
    DESIGN_INDEX,
    INDEX_NAMES,
    MARKDOWN_EXCLUDED_PARTS,
    MARKDOWN_GLOB,
    PYTHON_CACHE_DIR,
    PYTHON_TEST_GLOB,
    REPO,
    REQ_PATTERN,
    REQ_PREFIX_PATTERN,
    SECTION_PATTERN,
    SPEC_DIR,
    SPEC_INDEX,
    TEST_MATRIX,
    TESTS_DIR,
    binding_comment_re,
)
from spec_driven_profile import (
    BINDING_ANCHOR_RE,
    D_DEF_RE,
    PROFILE,
    frontmatter_aspect,
    numbered_lines,
)

TEST_DEFINITION_RE = re.compile(PROFILE["test_definition"])
TESTS_COMMENT_RE = binding_comment_re("tests")

REQ_DEF_RE = re.compile(rf"^### ({REQ_PATTERN}): ", re.M)
REQ_ID_RE = re.compile(rf"^{REQ_PATTERN}$")
S_DEF_RE = re.compile(rf"^## ({SECTION_PATTERN}): ", re.M)
ROW_RE = re.compile(rf"^\|({REQ_PATTERN})\|")
TEST_NAME_RE = re.compile(r"\btest_[a-z0-9_]+\b")
TEST_PATH_RE = re.compile(rf"{re.escape(TESTS_DIR)}/test_[a-z0-9_]+\.py")
MARKDOWN_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")


def test_names(cell):
    return TEST_NAME_RE.findall(TEST_PATH_RE.sub("", cell))


def read(rel):
    return (REPO / rel).read_text(encoding="utf-8")


def spec_files():
    return sorted((REPO / SPEC_DIR).glob(MARKDOWN_GLOB))


def design_files():
    return sorted((REPO / DESIGN_DIR).glob(MARKDOWN_GLOB))


EXCLUDED_SCAN_PARTS = MARKDOWN_EXCLUDED_PARTS | {"science"}


def markdown_files():
    return sorted(path for path in REPO.rglob(MARKDOWN_GLOB)
                  if not EXCLUDED_SCAN_PARTS.intersection(path.parts))


def check_markdown_links():
    errors = []
    for path in markdown_files():
        rel = path.relative_to(REPO)
        text = path.read_text(encoding="utf-8")
        for match in MARKDOWN_LINK_RE.finditer(text):
            target = match.group(1).strip()
            if target.startswith("<") and ">" in target:
                target = target[1:target.index(">")]
            else:
                parts = target.split()
                target = parts[0] if parts else ""
            parsed = urlparse(target)
            if parsed.scheme or target.startswith("//") or not parsed.path:
                continue
            clean = unquote(parsed.path)
            candidate = REPO / clean.lstrip("/") if clean.startswith("/") else path.parent / clean
            if not candidate.exists():
                errors.append(f"{rel}: Markdown link target does not exist: {target}")
    return errors


def collect():
    req_defs = {}
    s_defs = {}
    owning_section = {}
    errors = []
    for path in spec_files():
        if path.name in INDEX_NAMES:
            continue
        rel = path.relative_to(REPO)
        text = path.read_text(encoding="utf-8")
        aspect = frontmatter_aspect(rel, text)
        section = S_DEF_RE.search(text)
        for match in S_DEF_RE.finditer(text):
            anchor = match.group(1)
            if aspect is None:
                errors.append(f"{rel}: missing frontmatter aspect for definition {anchor}")
            elif not anchor.startswith(f"S-{aspect}-"):
                errors.append(
                    f"{rel}: definition {anchor} does not use frontmatter aspect {aspect}"
                )
        for match in REQ_DEF_RE.finditer(text):
            anchor = match.group(1)
            req_defs[anchor] = rel
            if aspect is None:
                errors.append(f"{rel}: missing frontmatter aspect for definition {anchor}")
            elif not anchor.startswith(f"REQ-{aspect}-"):
                errors.append(
                    f"{rel}: definition {anchor} does not use frontmatter aspect {aspect}"
                )
        if section:
            s_defs[section.group(1)] = rel
            for match in REQ_DEF_RE.finditer(text):
                owning_section[match.group(1)] = section.group(1)
    d_defs = {}
    for path in design_files():
        if path.name in INDEX_NAMES:
            continue
        rel = path.relative_to(REPO)
        text = path.read_text(encoding="utf-8")
        aspect = frontmatter_aspect(rel, text)
        for match in D_DEF_RE.finditer(text):
            anchor = match.group(1)
            d_defs[anchor] = rel
            if aspect is None:
                errors.append(f"{rel}: missing frontmatter aspect for definition {anchor}")
    return req_defs, s_defs, owning_section, d_defs, errors


def matrix_rows():
    rows = []
    for line in read(TEST_MATRIX).splitlines():
        cells = [c.strip() for c in line.split("|")]
        if len(cells) >= 7 and REQ_ID_RE.match(cells[1]):
            rows.append(cells[1:7])
    return rows


def test_files():
    files = {}
    for path in sorted((REPO / TESTS_DIR).rglob("*")):
        if not path.is_file() or PYTHON_CACHE_DIR in path.parts:
            continue
        try:
            files[str(path.relative_to(REPO))] = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
    return files


# implements: REQ-SCOPE-2, D-PHUSE-43
def collect_test_bindings(files):
    """Map each test definition to the anchors of the `tests:` comment above it."""
    bindings = {}
    errors = []
    for path, text in files.items():
        pending = []
        for lineno, line in numbered_lines(text):
            marker = TESTS_COMMENT_RE.match(line)
            if marker:
                pending.append((lineno, marker.group(1)))
                continue
            if COMMENT_START_RE.match(line) or line.lstrip().startswith("@"):
                continue
            definition = TEST_DEFINITION_RE.match(line)
            if definition:
                groups = definition.groupdict()
                name = groups["py"] or f"{groups['suite']}.{groups['case']}"
                anchors = bindings.setdefault(name, set())
                for item_line, content in pending:
                    for item in (part.strip() for part in content.split(",")):
                        if BINDING_ANCHOR_RE.fullmatch(item):
                            anchors.add(item)
                        else:
                            errors.append(
                                f"{path}:{item_line}: `tests:` lists {item!r}; only REQ and "
                                "decision anchors are allowed"
                            )
            else:
                for item_line, _ in pending:
                    errors.append(
                        f"{path}:{item_line}: `tests:` comment not above a test definition"
                    )
            pending = []
        for item_line, _ in pending:
            errors.append(f"{path}:{item_line}: `tests:` comment not above a test definition")
    return bindings, errors


def check_test_bindings(rows, bindings):
    errors = []
    names_by_req = {}
    for req_id, _section, _rule, tests, _scenario, status in rows:
        if status != "done":
            continue
        for name in test_names(tests):
            names_by_req.setdefault(req_id, set()).add(name)
            if name in bindings and req_id not in bindings[name]:
                errors.append(
                    f"test-matrix row {req_id}: test {name} lacks a `tests: {req_id}` comment"
                )
    for name, anchors in sorted(bindings.items()):
        for anchor in sorted(a for a in anchors if a.startswith("REQ-")):
            if name not in names_by_req.get(anchor, set()):
                errors.append(
                    f"test {name} cites {anchor} but the {anchor} row does not list it as done"
                )
    return errors


# implements: REQ-SCOPE-2, D-PHUSE-40
def check_spec_index_ranges(s_defs, req_defs, spec_index):
    errors = []
    for section, rel in s_defs.items():
        count = sum(1 for req_id, owner in req_defs.items() if owner == rel)
        row = re.search(rf"\| {section} \|[^|]*\({REQ_PREFIX_PATTERN}-1 to (\d+)\)", spec_index)
        if row is None:
            if count:
                errors.append(
                    f"{SPEC_INDEX}: row {section} has no 'REQ-<ASPECT>-1 to {count}' range"
                )
        elif int(row.group(1)) != count:
            errors.append(
                f"{SPEC_INDEX}: row {section} lists {row.group(1)} requirements, "
                f"{rel} defines {count}"
            )
    return errors


def check(req_defs, s_defs, owning_section, d_defs):
    errors = []
    rows = matrix_rows()
    row_ids = {cells[0] for cells in rows}

    for cells in rows:
        req_id, section, _rule, tests, _scenario, status = cells
        if req_id not in req_defs:
            errors.append(f"test-matrix row {req_id}: no such REQ definition in {SPEC_DIR}/")
        elif owning_section.get(req_id) != section:
            errors.append(
                f"test-matrix row {req_id}: section {section} is not the owning "
                f"section ({owning_section.get(req_id)})"
            )
        if section and section not in s_defs:
            errors.append(f"test-matrix row {req_id}: section {section} is not defined")
        if status == "todo":
            errors.append(f"test-matrix row {req_id}: status todo is not allowed")
        if status == "done":
            names = test_names(tests)
            if not names:
                errors.append(f"test-matrix row {req_id}: status done without test")
            for name in names:
                if not any(
                    f"def {name}(" in p.read_text(encoding="utf-8")
                    for p in (REPO / TESTS_DIR).glob(PYTHON_TEST_GLOB)
                ):
                    errors.append(f"test-matrix row {req_id}: test {name} does not exist")

    for req_id in req_defs:
        if req_id not in row_ids:
            errors.append(f"{req_defs[req_id]}: {req_id} has no test-matrix row")

    index = read(DESIGN_INDEX)
    for anchor in d_defs:
        if not re.search(rf"^\| {anchor} \|", index, re.M):
            errors.append(f"{DESIGN_INDEX}: decision index misses {anchor}")

    spec_index = read(SPEC_INDEX)
    for anchor in s_defs:
        if not re.search(rf"\| {anchor} \|", spec_index):
            errors.append(f"{SPEC_INDEX}: section index misses {anchor}")

    errors += check_spec_index_ranges(s_defs, req_defs, spec_index)

    bindings, binding_errors = collect_test_bindings(test_files())
    errors += binding_errors
    errors += check_test_bindings(rows, bindings)

    for _link, section in DESIGN_FILES_ROW_RE.findall(index):
        if section not in s_defs:
            errors.append(
                f"{DESIGN_INDEX}: files table cites undefined section {section}"
            )

    return errors


def main():
    req_defs, s_defs, owning_section, d_defs, errors = collect()
    errors += check(req_defs, s_defs, owning_section, d_defs)
    errors += check_markdown_links()
    for error in errors:
        print(f"error: {error}", file=sys.stderr)
    print(
        f"{len(req_defs)} requirements, {len(s_defs)} sections, {len(d_defs)} "
        f"decisions, {len(matrix_rows())} matrix rows, {len(errors)} errors"
    )
    return 2 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
