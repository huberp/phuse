"""Check store schema drift for Python + SQLite projects.

Checks that every table in the project store path has a row in the store
schema map and every map row cites an existing table and decision.

Exit codes: 0 ok, 2 errors.
"""

import re
import sys

from spec_driven_profile import REPO, decision_pattern, load_profile

PROFILE = load_profile()
DECISION_PATTERN = decision_pattern(PROFILE)
STORE_PATH = "src/phuse/store.py"
SCHEMA_MAP = "docs/design/indexing.md"
DESIGN_DIR = "docs/design"

SCHEMA_TABLE_RE = re.compile(r"CREATE (?:VIRTUAL )?TABLE IF NOT EXISTS (\w+)")
SCHEMA_MAP_ROW_RE = re.compile(rf"^\| `(\w+)` \| ({DECISION_PATTERN}) \|")
D_DEF_RE = re.compile(rf"^## ({DECISION_PATTERN}): ", re.M)


def read(rel):
    return (REPO / rel).read_text(encoding="utf-8")


def decision_defs():
    anchors = set()
    for path in sorted((REPO / DESIGN_DIR).glob("*.md")):
        if path.name == "Design-Index.md":
            continue
        anchors.update(
            match.group(1)
            for match in D_DEF_RE.finditer(path.read_text(encoding="utf-8"))
        )
    return anchors


def check():
    errors = []
    tables = set(SCHEMA_TABLE_RE.findall(read(STORE_PATH)))
    mapping = {}
    for line in read(SCHEMA_MAP).splitlines():
        row = SCHEMA_MAP_ROW_RE.match(line)
        if row:
            mapping[row.group(1)] = row.group(2)
    decisions = decision_defs()
    for table in sorted(tables - set(mapping)):
        errors.append(
            f"{STORE_PATH}: table {table} has no row in the store schema map "
            f"({SCHEMA_MAP})"
        )
    for table in sorted(set(mapping) - tables):
        errors.append(
            f"{SCHEMA_MAP}: schema map row {table} does not exist in {STORE_PATH}"
        )
    for table, decision in sorted(mapping.items()):
        if decision not in decisions:
            errors.append(
                f"{SCHEMA_MAP}: schema map row {table} cites undefined decision {decision}"
            )
    return errors, len(tables), len(mapping)


def main():
    errors, table_count, mapping_count = check()
    for error in errors:
        print(f"error: {error}", file=sys.stderr)
    print(f"{table_count} tables, {mapping_count} schema rows, {len(errors)} errors")
    return 2 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
