import subprocess
import sys
from pathlib import Path


def test_drift():
    script = Path(__file__).resolve().parent.parent / "scripts" / "check_drift.py"
    result = subprocess.run(
        [sys.executable, str(script)], capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr


def _load_script(name="check_drift"):
    import importlib.util

    script = Path(__file__).resolve().parent.parent / "scripts" / f"{name}.py"
    sys.path.insert(0, str(script.parent))
    try:
        spec = importlib.util.spec_from_file_location(name, script)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


# tests: REQ-SCOPE-2, D-PHUSE-57
def test_checks_share_spec_and_design_directories(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parent.parent / "scripts"))
    import spec_driven_common as common

    monkeypatch.setattr(common, "REPO", tmp_path)
    monkeypatch.setattr(common, "SPEC_DIR", "docs/requirements")
    monkeypatch.setattr(common, "DESIGN_DIR", "docs/decisions")
    spec = Path(common.SPEC_DIR) / "scope.md"
    design = Path(common.DESIGN_DIR) / "scope.md"
    for path in (spec, design):
        (tmp_path / path).parent.mkdir(parents=True)
    (tmp_path / spec).write_text(
        "---\naspect: SCOPE\n---\n## S-SCOPE-1: Scope\n### REQ-SCOPE-2: Artifacts\n"
    )
    (tmp_path / design).write_text(
        "---\naspect: SCOPE\n---\n## D-PHUSE-57: Shared settings\n\nSee REQ-SCOPE-2.\n"
    )

    checker = _load_script("check_anchors")
    anchors, errors = checker.collect_anchors(checker.scan_files())
    assert not errors
    assert checker.check_design(anchors) == ([], [])
    reqs, sections, _, decisions, errors = _load_script().collect()
    assert not errors
    assert set(anchors) == {*reqs, *sections, *decisions} == {"REQ-SCOPE-2", "S-SCOPE-1", "D-PHUSE-57"}
    assert _load_script("check_store").decision_defs() == set(decisions)


# tests: REQ-SCOPE-2, D-PHUSE-60
def test_decision_prefix_derives_from_project_id(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parent.parent / "scripts"))
    import spec_driven_profile as profile

    assert profile.decision_pattern({"project_id": "OTHER"}) == r"D-OTHER-\d+"
    assert profile.decision_pattern({"project_id": "PHUSE"}) == profile.DECISION_PATTERN


# phuse-fixture: begin
def test_spec_index_range_must_match_requirement_count():
    mod = _load_script()
    req_defs = {f"REQ-XY-{n}": "docs/spec/x.md" for n in (1, 2, 3)}
    s_defs = {"S-XY-1": "docs/spec/x.md"}
    assert not mod.check_spec_index_ranges(s_defs, req_defs, "| [x](x.md) | S-XY-1 | X (REQ-XY-1 to 3) |")
    errors = mod.check_spec_index_ranges(s_defs, req_defs, "| [x](x.md) | S-XY-1 | X (REQ-XY-1 to 2) |")
    assert len(errors) == 1 and "lists 2" in errors[0]


def test_todo_matrix_row_is_rejected(monkeypatch):
    mod = _load_script()
    row = "|REQ-XY-1| S-XY-1 | rule | — | scenario | todo |\n"
    monkeypatch.setattr(mod, "read", lambda rel: row if rel.endswith("test-matrix.md") else "")
    errors = mod.check({"REQ-XY-1": "docs/spec/x.md"}, {"S-XY-1": "docs/spec/x.md"},
                       {"REQ-XY-1": "S-XY-1"}, {})
    assert any("todo" in e for e in errors)


PY_TESTS = (
    "# tests: REQ-XY-1, D-PHUSE-1\n"
    "def test_a():\n    pass\n\n"
    "# tests: REQ-XY-2\n@pytest.mark.parametrize('x', [1])\n"
    "def test_b(x):\n    pass\n\n"
    "def test_c():\n    pass\n"
)


def test_bindings_attach_comment_to_next_definition():
    mod = _load_script()
    bindings, errors = mod.collect_test_bindings({"tests/test_x.py": PY_TESTS})
    assert not errors
    assert bindings == {"test_a": {"REQ-XY-1", "D-PHUSE-1"}, "test_b": {"REQ-XY-2"}, "test_c": set()}


def test_bindings_skip_fixture_lines():
    mod = _load_script()
    text = (
        "# phuse-fixture: begin\n"
        "# tests: not an anchor\n"
        "# phuse-fixture: end\n"
        "# tests: REQ-XY-1\n"
        "def test_a():\n"
        "    pass\n"
    )
    bindings, errors = mod.collect_test_bindings({"tests/test_x.py": text})
    assert not errors
    assert bindings == {"test_a": {"REQ-XY-1"}}


def test_bindings_support_cpp_comment_syntax_and_gtest_names():
    mod = _load_script()
    text = "// tests: REQ-XY-3\nTEST(Suite, Case) {\n}\n/* tests: REQ-XY-4 */\nTEST_F(Fx, Other) {}\n"
    bindings, errors = mod.collect_test_bindings({"tests/x_test.cpp": text})
    assert not errors
    assert bindings == {"Suite.Case": {"REQ-XY-3"}, "Fx.Other": {"REQ-XY-4"}}


def test_bindings_reject_orphan_section_anchor_and_garbage():
    mod = _load_script()
    text = (
        "# tests: REQ-XY-1\nx = 1\n\n"
        "# tests: S-XY-1\ndef test_s():\n    pass\n\n"
        "# tests: nonsense\ndef test_g():\n    pass\n"
    )
    _, errors = mod.collect_test_bindings({"tests/test_x.py": text})
    assert len(errors) == 3
    assert any("not above a test definition" in e for e in errors)
    assert any("S-XY-1" in e for e in errors)
    assert any("nonsense" in e for e in errors)


def test_matrix_rows_and_bindings_must_agree_both_ways():
    mod = _load_script()
    rows = [["REQ-XY-1", "S-XY-1", "r", "test_a", "s", "done"],
            ["REQ-XY-2", "S-XY-1", "r", "test_b", "s", "done"]]
    ok = {"test_a": {"REQ-XY-1"}, "test_b": {"REQ-XY-2"}}
    assert not mod.check_test_bindings(rows, ok)
    missing = mod.check_test_bindings(rows, {"test_a": {"REQ-XY-1"}, "test_b": set()})
    assert len(missing) == 1 and "test_b" in missing[0] and "REQ-XY-2" in missing[0]
    extra = mod.check_test_bindings(rows, {**ok, "test_c": {"REQ-XY-1"}})
    assert len(extra) == 1 and "test_c" in extra[0]
# phuse-fixture: end


def test_markdown_scan_skips_the_science_directory(tmp_path, monkeypatch):
    mod = _load_script()
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "broken.md").write_text("[x](missing.md)\n")
    (tmp_path / "science").mkdir()
    (tmp_path / "science" / "broken.md").write_text("[x](missing.md)\n")
    monkeypatch.setattr(mod, "REPO", tmp_path)
    errors = mod.check_markdown_links()
    assert any("docs" in e and "broken.md" in e for e in errors)
    assert not any("science" in e for e in errors)
