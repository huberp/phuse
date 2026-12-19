import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PROFILE_PATH = REPO / ".spec-driven" / "profile.yaml"
FRONTMATTER_RE = re.compile(r"\A---\nslug: ([A-Z][A-Z0-9]*)\n---\n")


def load_profile():
    profile = {}
    for line in PROFILE_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, value = line.split(":", 1)
        profile[key.strip()] = value.strip()
    return profile


def frontmatter_slug(path, text):
    if path.parts[:2] not in (("docs", "spec"), ("docs", "design")) or len(path.parts) != 3:
        return None
    match = FRONTMATTER_RE.match(text)
    return match.group(1) if match else None


def decision_prefix(profile):
    return profile["decision_anchor"].removesuffix("-<NN>")


def decision_pattern(profile):
    return rf"{decision_prefix(profile)}-\d+"
