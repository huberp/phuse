import importlib.util
import subprocess
import sys
from pathlib import Path


def _load_script():
    script = Path(__file__).resolve().parent.parent / "scripts" / "check_anchors.py"
    sys.path.insert(0, str(script.parent))
    try:
        spec = importlib.util.spec_from_file_location("check_anchors", script)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


def _write(tmp_path, rel, text):
    p = tmp_path / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return p


def test_anchors():
    script = Path(__file__).resolve().parent.parent / "scripts" / "check_anchors.py"
    result = subprocess.run(
        [sys.executable, str(script)], capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr


def test_spec_file_without_frontmatter_slug_is_rejected(tmp_path, monkeypatch):
    mod = _load_script()
    _write(tmp_path, "docs/spec/a.md", "## S-ALPHA-1: A\n\n### REQ-ALPHA-1: R\n")
    monkeypatch.setattr(mod, "REPO", tmp_path)
    anchors, errors = mod.collect_anchors(mod.scan_files())
    assert not anchors
    assert any("frontmatter" in e for e in errors)


def test_definition_slug_must_match_frontmatter(tmp_path, monkeypatch):
    mod = _load_script()
    _write(tmp_path, "docs/spec/a.md", "---\nslug: ALPHA\n---\n\n## S-BETA-1: A\n")
    monkeypatch.setattr(mod, "REPO", tmp_path)
    anchors, errors = mod.collect_anchors(mod.scan_files())
    assert not anchors
    assert any("slug" in e for e in errors)


def test_s_and_req_definitions_outside_spec_are_rejected(tmp_path, monkeypatch):
    mod = _load_script()
    _write(tmp_path, "docs/architecture/x.md", "---\nslug: ARCH\n---\n\n## S-ARCH-1: X\n")
    _write(tmp_path, "docs/architecture/y.md", "### REQ-ARCH-1: Y\n")
    monkeypatch.setattr(mod, "REPO", tmp_path)
    anchors, errors = mod.collect_anchors(mod.scan_files())
    assert not anchors
    assert len([e for e in errors if "docs/spec/" in e]) == 2


def test_d_definition_outside_spec_is_allowed(tmp_path, monkeypatch):
    mod = _load_script()
    _write(tmp_path, "docs/design/d.md", "---\nslug: DESIGN\n---\n\n## D-PHUSE-27: Decision\n")
    monkeypatch.setattr(mod, "REPO", tmp_path)
    anchors, errors = mod.collect_anchors(mod.scan_files())
    assert "D-PHUSE-27" in anchors
    assert not errors


def test_design_file_with_d_definition_requires_frontmatter(tmp_path, monkeypatch):
    mod = _load_script()
    _write(tmp_path, "docs/design/d.md", "## D-PHUSE-27: Decision\n")
    monkeypatch.setattr(mod, "REPO", tmp_path)
    anchors, errors = mod.collect_anchors(mod.scan_files())
    assert not anchors
    assert any("frontmatter" in e for e in errors)


def test_padded_serial_is_rejected(tmp_path, monkeypatch):
    mod = _load_script()
    _write(tmp_path, "docs/design/d.md", "## D-PHUSE-027: Decision\n")
    monkeypatch.setattr(mod, "REPO", tmp_path)
    anchors, errors = mod.collect_anchors(mod.scan_files())
    assert not anchors
    assert errors


def test_every_reference_resolves(tmp_path, monkeypatch):
    mod = _load_script()
    _write(
        tmp_path,
        "docs/spec/a.md",
        "---\nslug: ALPHA\n---\n\n## S-ALPHA-1: A\n\n### REQ-ALPHA-1: R\n\nSee REQ-ALPHA-1 and REQ-NOSUCH-9.\n",
    )
    monkeypatch.setattr(mod, "REPO", tmp_path)
    files = mod.scan_files()
    anchors, def_errors = mod.collect_anchors(files)
    assert not def_errors
    errors = mod.collect_references(files, anchors)
    assert any("REQ-NOSUCH-9" in e for e in errors)
    assert not any("REQ-ALPHA-1" in e for e in errors)


def test_crlf_frontmatter_accepted(tmp_path, monkeypatch):
    # read_text() normalizes CRLF, so the linter stays newline-agnostic
    # (the indexer is not: it decodes raw bytes, see test_phuse.py)
    mod = _load_script()
    _write(tmp_path, "docs/spec/a.md", "---\r\nslug: ALPHA\r\n---\r\n\r\n## S-ALPHA-1: A\n")
    monkeypatch.setattr(mod, "REPO", tmp_path)
    anchors, errors = mod.collect_anchors(mod.scan_files())
    assert "S-ALPHA-1" in anchors
    assert not errors
