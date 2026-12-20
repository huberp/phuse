import subprocess
import sys
from pathlib import Path


def test_drift():
    script = Path(__file__).resolve().parent.parent / "scripts" / "check_drift.py"
    result = subprocess.run(
        [sys.executable, str(script)], capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr


def _load_script():
    import importlib.util

    script = Path(__file__).resolve().parent.parent / "scripts" / "check_drift.py"
    sys.path.insert(0, str(script.parent))
    try:
        spec = importlib.util.spec_from_file_location("check_drift", script)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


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
# phuse-fixture: end
