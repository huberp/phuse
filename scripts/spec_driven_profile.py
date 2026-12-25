import re

import spec_driven_common as common

FIXTURE_MARK = "phuse-fixture"
FIXTURE_BEGIN = f"{FIXTURE_MARK}: begin"
FIXTURE_END = f"{FIXTURE_MARK}: end"


def numbered_lines(text):
    """(lineno, line) pairs without fixture lines: a line carrying `phuse-fixture`
    and the lines between a `#` begin marker and a `#` end marker (D-PHUSE-41)."""
    in_fixture = False
    for lineno, line in enumerate(text.splitlines(), start=1):
        comment = line.strip().startswith("#")
        if comment and FIXTURE_BEGIN in line:
            in_fixture = True
        elif comment and FIXTURE_END in line:
            in_fixture = False
        elif not in_fixture and FIXTURE_MARK not in line:
            yield lineno, line


def load_profile():
    profile = {}
    for line in common.PROFILE_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, value = line.split(":", 1)
        profile[key.strip()] = value.strip()
    return profile


# implements: REQ-SCOPE-2, D-PHUSE-57, D-PHUSE-60
def frontmatter_aspect(path, text):
    if path.parent.as_posix() not in (common.SPEC_DIR, common.DESIGN_DIR):
        return None
    match = common.FRONTMATTER_RE.match(text)
    return match.group(1) if match else None


# implements: REQ-SCOPE-2, D-PHUSE-60
def decision_prefix(profile):
    return f"D-{profile['project_id']}"


def decision_pattern(profile):
    return rf"{decision_prefix(profile)}-\d+"


PROFILE = load_profile()
DECISION_PATTERN = decision_pattern(PROFILE)
D_DEF_RE = re.compile(rf"^## ({DECISION_PATTERN}): ", re.M)
BINDING_ANCHOR_RE = re.compile(rf"{common.REQ_PATTERN}|{DECISION_PATTERN}")
