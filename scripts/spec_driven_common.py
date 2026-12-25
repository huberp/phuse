"""Project-neutral conventions shared by the spec-driven checks."""

import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PROFILE_PATH = REPO / ".spec-driven" / "profile.yaml"

DOCS_DIR = "docs"
SPEC_DIR = f"{DOCS_DIR}/spec"
DESIGN_DIR = f"{DOCS_DIR}/design"
ARCHITECTURE_DIR = f"{DOCS_DIR}/architecture"
SPEC_INDEX_NAME = "Spec-Index.md"
DESIGN_INDEX_NAME = "Design-Index.md"
INDEX_NAMES = {SPEC_INDEX_NAME, DESIGN_INDEX_NAME}
SPEC_INDEX = f"{SPEC_DIR}/{SPEC_INDEX_NAME}"
DESIGN_INDEX = f"{DESIGN_DIR}/{DESIGN_INDEX_NAME}"
GLOSSARY = f"{SPEC_DIR}/Glossary.md"
TEST_MATRIX = f"{DOCS_DIR}/test-matrix.md"

SRC_DIR = "src"
TESTS_DIR = "tests"
SCRIPTS_DIR = "scripts"
PYTHON_CACHE_DIR = "__pycache__"
EGG_INFO_SUFFIX = ".egg-info"
PYTHON_TEST_GLOB = "test_*.py"
MARKDOWN_GLOB = "*.md"
MARKDOWN_EXCLUDED_PARTS = {".git", ".venv"}

# Root directories containing code files to be scanned for anchor references.
ANCHOR_CODE_ROOTS = (SRC_DIR, TESTS_DIR, SCRIPTS_DIR)
COVERAGE_CODE_ROOTS = (SRC_DIR, SCRIPTS_DIR)

# Files exempt from reference checks, e.g., deliberately fake anchors.
EXEMPT_FROM_REFERENCES = frozenset()

RULE_FILES = {
    f"{DOCS_DIR}/writing-guardrails.md": "WG",
    f"{DOCS_DIR}/spec-writing-guardrails.md": "SWG",
    f"{DOCS_DIR}/design-writing-guardrail.md": "DWG",
}
DESIGN_MAX_LINES = 200
DECISION_FIELDS = ("Serves", "Decision", "Risk", "Constraint", "Contract", "RejectedAlternatives")
OPTIONAL_FIELDS = {"Contract"}
CONTRACT_PREFIXES = ("pre:", "post:", "inv:")
DECISION_STATUSES = ("draft", "active", "superseded")
BANNED_WORDS = ("might", "maybe", "probably", "somehow", "thing", "stuff")
BANNED_ABBREVIATIONS = ("etc.", "e.g.", "i.e.", "vs.")

FRONTMATTER_RE = re.compile(r"\A---\naspect: ([A-Z][A-Z0-9]*)\n---\n")
ASPECT_PATTERN = r"[A-Z][A-Z0-9]+"
SECTION_PATTERN = rf"S-{ASPECT_PATTERN}-\d+"
REQ_PREFIX_PATTERN = rf"REQ-{ASPECT_PATTERN}"
REQ_PATTERN = rf"{REQ_PREFIX_PATTERN}-\d+"
REQ_TOKEN_RE = re.compile(REQ_PATTERN)
COMMENT_START_RE = re.compile(r"^\s*(?:#|//|/\*|\*)")
# A row of the Design-Index files table: design file link, title, spec section.
DESIGN_FILES_ROW_RE = re.compile(
    rf"^\| \[[^]]+\]\(([^)]+)\) \| [^|]+ \| ({SECTION_PATTERN}) \|", re.M
)


def anchor_scan_globs():
    """Globs for files to be scanned for anchor references."""
    return (
        f"{DOCS_DIR}/{MARKDOWN_GLOB}",
        f"{SPEC_DIR}/{MARKDOWN_GLOB}",
        f"{DESIGN_DIR}/{MARKDOWN_GLOB}",
        f"{ARCHITECTURE_DIR}/{MARKDOWN_GLOB}",
        "README.md",
        "AGENTS.md",
        ".github/copilot-instructions.md",
    )


def binding_comment_re(keyword):
    return re.compile(rf"{COMMENT_START_RE.pattern}\s*{re.escape(keyword)}:\s*(.*?)\s*(?:\*/)?\s*$")
