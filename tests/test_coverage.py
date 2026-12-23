import importlib.util
import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "report_coverage.py"


def _load_script():
    sys.path.insert(0, str(SCRIPT.parent))
    try:
        spec = importlib.util.spec_from_file_location("report_coverage", SCRIPT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


def test_report_runs_and_never_fails():
    result = subprocess.run([sys.executable, str(SCRIPT)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert {"requirements", "decisions", "decision_without_requirement", "errors"} <= set(report)


# phuse-fixture: begin
PY_CODE = (
    "# implements: REQ-XY-1, D-PHUSE-1\n"
    "# implements: REQ-XY-3 to REQ-XY-4\n"
    "@decorator\n"
    "def a():\n    pass\n\n"
    "# implements: REQ-XY-2\n"
    "class B:\n    pass\n\n"
    "def c():\n    pass\n"
)


def test_implements_binds_to_next_definition_and_expands_ranges():
    mod = _load_script()
    defs, errors = mod.collect_implements({"src/x.py": PY_CODE})
    assert not errors
    by_name = {d["name"]: d for d in defs}
    assert by_name["a"]["anchors"] == {"REQ-XY-1", "D-PHUSE-1", "REQ-XY-3", "REQ-XY-4"}
    assert by_name["B"]["anchors"] == {"REQ-XY-2"}
    assert "c" not in by_name


def test_implements_supports_cpp_comments():
    mod = _load_script()
    text = "// implements: REQ-XY-1\nint add(int a, int b) {\n  return a;\n}\n"
    defs, errors = mod.collect_implements({"src/x.cpp": text})
    assert not errors
    assert [(d["name"], d["anchors"]) for d in defs] == [("add", {"REQ-XY-1"})]


def test_implements_rejects_orphan_section_anchor_and_garbage():
    mod = _load_script()
    text = (
        "# implements: REQ-XY-1\nx = 1\n\n"
        "# implements: S-XY-1\ndef f():\n    pass\n\n"
        "# implements: nonsense\ndef g():\n    pass\n"
    )
    _, errors = mod.collect_implements({"src/x.py": text})
    assert len(errors) == 3


def test_report_lists_gaps_and_direction_warnings():
    mod = _load_script()
    defs, _ = mod.collect_implements({"src/x.py": PY_CODE})
    report = mod.build_report(
        defs,
        req_ids={"REQ-XY-1", "REQ-XY-2", "REQ-XY-3", "REQ-XY-4", "REQ-XY-5", "REQ-XY-6"},
        not_testable={"REQ-XY-6"},
        decision_reqs={"D-PHUSE-1": {"REQ-XY-9"}, "D-PHUSE-2": {"REQ-XY-1"}},
    )
    assert report["requirements"]["gaps"] == ["REQ-XY-5"]
    assert report["decisions"]["gaps"] == ["D-PHUSE-2"]
    assert report["decision_without_requirement"] == [
        {"definition": "src/x.py:a", "line": 4, "decision": "D-PHUSE-1", "expected": ["REQ-XY-9"]}
    ]


def test_design_index_rows_expand_requirement_ranges():
    mod = _load_script()
    text = (
        "| D-PHUSE-13 | t | REQ-XY-1 to REQ-XY-3, REQ-ZZ-5 |\n"
        "| D-PHUSE-14 | t | REQ-XY-2 |\n"
    )
    assert mod.design_index_requirements(text) == {
        "D-PHUSE-13": {"REQ-XY-1", "REQ-XY-2", "REQ-XY-3", "REQ-ZZ-5"},
        "D-PHUSE-14": {"REQ-XY-2"},
    }
# phuse-fixture: end


# tests: REQ-SCOPE-2, D-PHUSE-44, D-PHUSE-57
def test_code_files_cover_src_and_scripts():
    mod = _load_script()
    roots = {Path(path).parts[0] for path in mod.code_files()}
    assert roots == {"src", "scripts"}
