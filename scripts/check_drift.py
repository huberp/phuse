"""Check spec, test-matrix, and test drift.

Enforces cross-document consistency that the anchor check cannot see:

- Every test-matrix row ID is a defined `REQ-<SLUG>-<NN>` anchor.
- Every `REQ-<SLUG>-<NN>` definition in `docs/spec/` has a test-matrix row.
- Every row's Section cell is the owning spec section of that row's requirement.
- Every row with status `done` names at least one test function that exists in
  `tests/`.
- Every `S`/`REQ` definition uses its spec file's frontmatter slug, and every
  design file with decision definitions declares a frontmatter slug.
- Every decision-anchor definition in `docs/design/` appears in the
  `docs/design/README.md` decision index.
- Every `S-<SLUG>-<NN>` definition in `docs/spec/` appears in the
  `docs/spec/README.md` section index.
- Every spec section in the `docs/design/README.md` files table is defined.
- Every store table in the profile's store path (`SCHEMA`) has a row in the store
  schema map (`docs/design/indexing.md`), citing a defined decision; no map
  row cites a table that does not exist.
- The user-facing algorithm guide (`docs/how-it-works.md`) exists, cites every
  decision in `GUIDE_REQUIRED_ANCHORS`, and the top-level `README.md` links
  it: an algorithm change that touches one of those decisions must confront
  the guide.

Exit codes: 0 ok, 2 errors.
"""

import re
import sys

from spec_driven_profile import (
    REPO,
    decision_pattern,
    decision_prefix,
    frontmatter_slug,
    load_profile,
)

PROFILE = load_profile()
DECISION_PATTERN = decision_pattern(PROFILE)
DECISION_PREFIX = decision_prefix(PROFILE)
STORE_PATH = PROFILE["store_path"]

REQ_DEF_RE = re.compile(r"^### (REQ-[A-Z][A-Z0-9]+-\d+): ", re.M)
REQ_ID_RE = re.compile(r"^REQ-[A-Z][A-Z0-9]+-\d+$")
S_DEF_RE = re.compile(r"^## (S-[A-Z][A-Z0-9]+-\d+): ", re.M)
D_DEF_RE = re.compile(rf"^## ({DECISION_PATTERN}): ", re.M)
ROW_RE = re.compile(r"^\|(REQ-[A-Z][A-Z0-9]+-\d+)\|")
TEST_NAME_RE = re.compile(r"\btest_[a-z0-9_]+\b")
TEST_PATH_RE = re.compile(r"tests/test_[a-z0-9_]+\.py")
SCHEMA_TABLE_RE = re.compile(r"CREATE (?:VIRTUAL )?TABLE IF NOT EXISTS (\w+)")
SCHEMA_MAP_ROW_RE = re.compile(rf"^\| `(\w+)` \| ({DECISION_PATTERN}) \|")
GUIDE = "docs/how-it-works.md"
# the decisions that own the behavior the guide explains; citing them makes the
# guide checkable: a changed or removed anchor breaks the citation (G6.5)
GUIDE_REQUIRED_ANCHORS = [
    f"{DECISION_PREFIX}-2",   # symbol-boundary chunking
    f"{DECISION_PREFIX}-10",  # vectors as normalized float32, cosine = dot product
    f"{DECISION_PREFIX}-12",  # hybrid retrieval via RRF
    f"{DECISION_PREFIX}-13",  # graph expansion
    f"{DECISION_PREFIX}-16",  # typo-tolerant query correction
    f"{DECISION_PREFIX}-19",  # unified ranking, kind filter
    f"{DECISION_PREFIX}-32",  # raw cosine sim beside the rank-relative score
    f"{DECISION_PREFIX}-33",  # model-specific minimum similarity, FTS bypass
]


def test_names(cell):
    return TEST_NAME_RE.findall(TEST_PATH_RE.sub("", cell))


def read(rel):
    return (REPO / rel).read_text(encoding="utf-8")


def spec_files():
    return sorted((REPO / "docs" / "spec").glob("*.md"))


def design_files():
    return sorted((REPO / "docs" / "design").glob("*.md"))


def collect():
    req_defs = {}
    s_defs = {}
    owning_section = {}
    errors = []
    for path in spec_files():
        if path.name == "README.md":
            continue
        rel = path.relative_to(REPO)
        text = path.read_text(encoding="utf-8")
        slug = frontmatter_slug(rel, text)
        section = S_DEF_RE.search(text)
        for match in S_DEF_RE.finditer(text):
            anchor = match.group(1)
            if slug is None:
                errors.append(f"{rel}: missing frontmatter slug for definition {anchor}")
            elif not anchor.startswith(f"S-{slug}-"):
                errors.append(
                    f"{rel}: definition {anchor} does not use frontmatter slug {slug}"
                )
        for match in REQ_DEF_RE.finditer(text):
            anchor = match.group(1)
            req_defs[anchor] = rel
            if slug is None:
                errors.append(f"{rel}: missing frontmatter slug for definition {anchor}")
            elif not anchor.startswith(f"REQ-{slug}-"):
                errors.append(
                    f"{rel}: definition {anchor} does not use frontmatter slug {slug}"
                )
        if section:
            s_defs[section.group(1)] = rel
            for match in REQ_DEF_RE.finditer(text):
                owning_section[match.group(1)] = section.group(1)
    d_defs = {}
    for path in design_files():
        if path.name == "README.md":
            continue
        rel = path.relative_to(REPO)
        text = path.read_text(encoding="utf-8")
        slug = frontmatter_slug(rel, text)
        for match in D_DEF_RE.finditer(text):
            anchor = match.group(1)
            d_defs[anchor] = rel
            if slug is None:
                errors.append(f"{rel}: missing frontmatter slug for definition {anchor}")
    return req_defs, s_defs, owning_section, d_defs, errors


def matrix_rows():
    rows = []
    for line in read("docs/test-matrix.md").splitlines():
        cells = [c.strip() for c in line.split("|")]
        if len(cells) >= 7 and REQ_ID_RE.match(cells[1]):
            rows.append(cells[1:7])
    return rows


def check(req_defs, s_defs, owning_section, d_defs):
    errors = []
    rows = matrix_rows()
    row_ids = {cells[0] for cells in rows}

    for cells in rows:
        req_id, section, _rule, tests, _scenario, status = cells
        if req_id not in req_defs:
            errors.append(f"test-matrix row {req_id}: no such REQ definition in docs/spec/")
        elif owning_section.get(req_id) != section:
            errors.append(
                f"test-matrix row {req_id}: section {section} is not the owning "
                f"section ({owning_section.get(req_id)})"
            )
        if section and section not in s_defs:
            errors.append(f"test-matrix row {req_id}: section {section} is not defined")
        if status == "done":
            names = test_names(tests)
            if not names:
                errors.append(f"test-matrix row {req_id}: status done without test")
            for name in names:
                if not any(
                    f"def {name}(" in p.read_text(encoding="utf-8")
                    for p in (REPO / "tests").glob("test_*.py")
                ):
                    errors.append(f"test-matrix row {req_id}: test {name} does not exist")

    for req_id in req_defs:
        if req_id not in row_ids:
            errors.append(f"{req_defs[req_id]}: {req_id} has no test-matrix row")

    index = read("docs/design/README.md")
    for anchor in d_defs:
        if not re.search(rf"^\| {anchor} \|", index, re.M):
            errors.append(f"docs/design/README.md: decision index misses {anchor}")

    spec_index = read("docs/spec/README.md")
    for anchor in s_defs:
        if not re.search(rf"\| {anchor} \|", spec_index):
            errors.append(f"docs/spec/README.md: section index misses {anchor}")

    for match in re.finditer(r"^\| \[[^]]+\]\([^)]+\) \| [^|]+ \| (S-[A-Z][A-Z0-9]+-\d+) \|", index, re.M):
        if match.group(1) not in s_defs:
            errors.append(
                f"docs/design/README.md: files table cites undefined section {match.group(1)}"
            )

    tables = set(SCHEMA_TABLE_RE.findall(read(STORE_PATH)))
    mapping = {}
    for line in (REPO / "docs" / "design" / "indexing.md").read_text(encoding="utf-8").splitlines():
        row = SCHEMA_MAP_ROW_RE.match(line)
        if row:
            mapping[row.group(1)] = row.group(2)
    for table in sorted(tables - set(mapping)):
        errors.append(
            f"{STORE_PATH}: table {table} has no row in the store schema map "
            f"(docs/design/indexing.md)"
        )
    for table in sorted(set(mapping) - tables):
        errors.append(
            f"docs/design/indexing.md: schema map row {table} does not exist in {STORE_PATH}"
        )
    for table, decision in sorted(mapping.items()):
        if decision not in d_defs:
            errors.append(
                f"docs/design/indexing.md: schema map row {table} cites undefined decision {decision}"
            )

    guide = read(GUIDE)
    for anchor in GUIDE_REQUIRED_ANCHORS:
        if not re.search(rf"\b{anchor}\b", guide):
            errors.append(f"{GUIDE}: guide misses required decision citation {anchor}")
    if not re.search(r"how-it-works\.md", read("README.md")):
        errors.append("README.md: the top-level README does not link the algorithm guide")

    return errors


def main():
    req_defs, s_defs, owning_section, d_defs, errors = collect()
    errors += check(req_defs, s_defs, owning_section, d_defs)
    for error in errors:
        print(f"error: {error}", file=sys.stderr)
    print(
        f"{len(req_defs)} requirements, {len(s_defs)} sections, {len(d_defs)} "
        f"decisions, {len(matrix_rows())} matrix rows, {len(errors)} errors"
    )
    return 2 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
