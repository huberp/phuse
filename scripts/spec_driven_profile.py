from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PROFILE_PATH = REPO / ".spec-driven" / "profile.yaml"


def load_profile():
    profile = {}
    for line in PROFILE_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, value = line.split(":", 1)
        profile[key.strip()] = value.strip()
    return profile


def decision_prefix(profile):
    return profile["decision_anchor"].removesuffix("-<NN>")


def decision_pattern(profile):
    return rf"{decision_prefix(profile)}-\d+"
