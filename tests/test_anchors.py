import importlib.util
import subprocess
import sys
from pathlib import Path
# phuse-fixture: begin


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
    # newline="\n" keeps the written bytes identical on every platform;
    # the default would translate "\r\n" to "\r\r\n" on Windows
    p.write_text(text, newline="\n")
    return p


def test_anchors():
    script = Path(__file__).resolve().parent.parent / "scripts" / "check_anchors.py"
    result = subprocess.run(
        [sys.executable, str(script)], capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr


def test_spec_file_without_frontmatter_aspect_is_rejected(tmp_path, monkeypatch):
    mod = _load_script()
    _write(tmp_path, "docs/spec/a.md", "## S-ALPHA-1: A\n\n### REQ-ALPHA-1: R\n")
    _write(tmp_path, "docs/spec/b.md", "---\nslug: BETA\n---\n\n## S-BETA-1: B\n")
    monkeypatch.setattr(mod, "REPO", tmp_path)
    anchors, errors = mod.collect_anchors(mod.scan_files())
    assert not anchors
    assert len([e for e in errors if "frontmatter" in e]) == 3


def test_definition_aspect_must_match_frontmatter(tmp_path, monkeypatch):
    mod = _load_script()
    _write(tmp_path, "docs/spec/a.md", "---\naspect: ALPHA\n---\n\n## S-BETA-1: A\n")
    monkeypatch.setattr(mod, "REPO", tmp_path)
    anchors, errors = mod.collect_anchors(mod.scan_files())
    assert not anchors
    assert any("aspect" in e for e in errors)


def test_s_and_req_definitions_outside_spec_are_rejected(tmp_path, monkeypatch):
    mod = _load_script()
    _write(tmp_path, "docs/architecture/x.md", "---\naspect: ARCH\n---\n\n## S-ARCH-1: X\n")
    _write(tmp_path, "docs/architecture/y.md", "### REQ-ARCH-1: Y\n")
    monkeypatch.setattr(mod, "REPO", tmp_path)
    anchors, errors = mod.collect_anchors(mod.scan_files())
    assert not anchors
    assert len([e for e in errors if "docs/spec/" in e]) == 2


def test_d_definition_outside_spec_is_allowed(tmp_path, monkeypatch):
    mod = _load_script()
    _write(tmp_path, "docs/design/d.md", "---\naspect: DESIGN\n---\n\n## D-PHUSE-27: Decision\n")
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
        "---\naspect: ALPHA\n---\n\n## S-ALPHA-1: A\n\n### REQ-ALPHA-1: R\n\nSee REQ-ALPHA-1 and REQ-NOSUCH-9.\n",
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
    _write(tmp_path, "docs/spec/a.md", "---\r\naspect: ALPHA\r\n---\r\n\r\n## S-ALPHA-1: A\n")
    monkeypatch.setattr(mod, "REPO", tmp_path)
    anchors, errors = mod.collect_anchors(mod.scan_files())
    assert "S-ALPHA-1" in anchors
    assert not errors


def _repo_with_anchor(tmp_path, monkeypatch, code):
    mod = _load_script()
    _write(tmp_path, "docs/spec/a.md", "---\naspect: ALPHA\n---\n\n## S-ALPHA-1: A\n\n### REQ-ALPHA-1: R\n")
    _write(tmp_path, "src/m.py", code)
    monkeypatch.setattr(mod, "REPO", tmp_path)
    anchors, _ = mod.collect_anchors(mod.scan_files())
    return mod, mod.collect_code_references(mod.code_files(), anchors)


def test_code_reference_must_resolve(tmp_path, monkeypatch):
    _, errors = _repo_with_anchor(
        tmp_path, monkeypatch, "# implements: REQ-ALPHA-1\n# implements: REQ-NOSUCH-9\n"
    )
    assert [e for e in errors if "REQ-NOSUCH-9" in e and "src/m.py:2" in e]
    assert not any("REQ-ALPHA-1" in e for e in errors)


def test_fixture_markers_exempt_fake_anchors(tmp_path, monkeypatch):
    code = (
        "a = 'REQ-NOSUCH-1'  # phuse-fixture\n"
        "# phuse-fixture: begin\n"
        "b = 'REQ-NOSUCH-2'\n"
        "# phuse-fixture: end\n"
        "c = 'REQ-NOSUCH-3'\n"
    )
    _, errors = _repo_with_anchor(tmp_path, monkeypatch, code)
    assert len(errors) == 1 and "REQ-NOSUCH-3" in errors[0]


def test_marker_text_in_code_does_not_open_a_fixture_block(tmp_path, monkeypatch):
    code = 'BEGIN = "phuse-fixture: begin"\nx = "REQ-NOSUCH-4"\n'
    _, errors = _repo_with_anchor(tmp_path, monkeypatch, code)
    assert len(errors) == 1 and "REQ-NOSUCH-4" in errors[0]


def _design_repo(tmp_path, monkeypatch, decision, design_aspect="ALPHA", extra="", index=None):
    mod = _load_script()
    _write(tmp_path, "docs/spec/a.md", "---\naspect: ALPHA\n---\n\n## S-ALPHA-1: A\n\n### REQ-ALPHA-1: R\n\n### REQ-ALPHA-2: R2\n")
    _write(tmp_path, "docs/design/a.md", f"---\naspect: {design_aspect}\n---\n\n{decision}{extra}")
    if index is not None:
        _write(tmp_path, "docs/design/Design-Index.md", index)
    monkeypatch.setattr(mod, "REPO", tmp_path)
    anchors, errors = mod.collect_anchors(mod.scan_files())
    assert not errors
    return mod.check_design(anchors)


GOOD = (
    "## D-PHUSE-1: T\n\nServes: REQ-ALPHA-1 to REQ-ALPHA-2\nDecision: Use X.\n"
    "Risk: none\nConstraint: none\nRejectedAlternatives: none considered\n"
)


def test_decision_with_all_fields_passes(tmp_path, monkeypatch):
    errors, warnings = _design_repo(tmp_path, monkeypatch, GOOD)
    assert not errors and not warnings


def test_decision_missing_or_misordered_field_is_rejected(tmp_path, monkeypatch):
    bad = GOOD.replace("Risk: none\n", "")
    errors, _ = _design_repo(tmp_path, monkeypatch, bad)
    assert any("Risk" in e for e in errors)
    swapped = GOOD.replace("Decision: Use X.\nRisk: none\n", "Risk: none\nDecision: Use X.\n")
    errors, _ = _design_repo(tmp_path, monkeypatch, swapped)
    assert any("order" in e for e in errors)


def test_contract_field_passes_between_constraint_and_alternatives(tmp_path, monkeypatch):
    ok = GOOD.replace("RejectedAlternatives:", "Contract: pre: x is set; post: y is stored; inv: z is unique.\nRejectedAlternatives:")
    errors, warnings = _design_repo(tmp_path, monkeypatch, ok)
    assert not errors and not warnings


def test_contract_without_clause_or_out_of_order_is_rejected(tmp_path, monkeypatch):
    plain = GOOD.replace("RejectedAlternatives:", "Contract: it works well.\nRejectedAlternatives:")
    errors, _ = _design_repo(tmp_path, monkeypatch, plain)
    assert any("Contract" in e and "pre:" in e for e in errors)
    late = GOOD + "Contract: pre: x is set.\n"
    errors, _ = _design_repo(tmp_path, monkeypatch, late)
    assert any("order" in e for e in errors)


def test_decision_without_serves_line_is_not_linted(tmp_path, monkeypatch):
    errors, _ = _design_repo(tmp_path, monkeypatch, "## D-PHUSE-1: T\n\nOld prose.\n")
    assert not errors


def test_serves_must_name_a_requirement_and_status_must_be_valid(tmp_path, monkeypatch):
    errors, _ = _design_repo(tmp_path, monkeypatch, GOOD.replace("REQ-ALPHA-1 to REQ-ALPHA-2", "S-ALPHA-1"))
    assert any("Serves" in e for e in errors)
    errors, _ = _design_repo(tmp_path, monkeypatch, GOOD + "Status: retired\n")
    assert any("Status" in e for e in errors)
    errors, _ = _design_repo(tmp_path, monkeypatch, GOOD + "Status: superseded\n")
    assert any("successor" in e for e in errors)


def test_design_aspect_needs_a_spec_aspect(tmp_path, monkeypatch):
    errors, _ = _design_repo(tmp_path, monkeypatch, "", design_aspect="BETA")
    assert any("BETA" in e for e in errors)


FILES_HEAD = "| File | Title | Spec section |\n| --- | --- | --- |\n"


def test_design_aspect_must_match_design_index_section(tmp_path, monkeypatch):
    row = "| [a.md](a.md) | Alpha | S-ALPHA-1 |\n"
    errors, _ = _design_repo(tmp_path, monkeypatch, GOOD, index=FILES_HEAD + row)
    assert not errors
    _write(tmp_path, "docs/spec/b.md", "---\naspect: BETA\n---\n\n## S-BETA-1: B\n")
    errors, _ = _design_repo(tmp_path, monkeypatch, GOOD, design_aspect="BETA", index=FILES_HEAD + row)
    assert any("BETA" in e and "S-ALPHA-1" in e for e in errors)
    errors, _ = _design_repo(tmp_path, monkeypatch, GOOD, index=FILES_HEAD)
    assert any("Design-Index" in e and "a.md" in e for e in errors)


def test_unreferenced_requirement_and_long_file_warn(tmp_path, monkeypatch):
    long = "x\n" * 205
    errors, warnings = _design_repo(
        tmp_path, monkeypatch, GOOD.replace("REQ-ALPHA-1 to REQ-ALPHA-2", "REQ-ALPHA-1"), extra=long
    )
    assert not errors
    assert any("REQ-ALPHA-2" in w for w in warnings)
    assert any("lines" in w for w in warnings)


def test_banned_word_in_linted_decision_warns(tmp_path, monkeypatch):
    _, warnings = _design_repo(tmp_path, monkeypatch, GOOD.replace("Use X.", "Maybe use X, e.g. Y."))
    assert len([w for w in warnings if "banned" in w]) == 2


def _rules_repo(tmp_path, monkeypatch, body, extra_ref=""):
    mod = _load_script()
    _write(tmp_path, "docs/writing-guardrails.md", body)
    _write(tmp_path, "docs/design-writing-guardrail.md", "DWG1: A rule.\n\n" + extra_ref)
    monkeypatch.setattr(mod, "REPO", tmp_path)
    return mod.collect_anchors(mod.scan_files())


def test_rule_ids_are_registered_per_file(tmp_path, monkeypatch):
    anchors, errors = _rules_repo(tmp_path, monkeypatch, "## Identity\n\nWG1: One.\n\nWG2: Two.\n")
    assert not errors and {"WG1", "WG2", "DWG1"} <= set(anchors)


def test_rule_id_gap_duplicate_and_wrong_prefix_are_rejected(tmp_path, monkeypatch):
    _, errors = _rules_repo(tmp_path, monkeypatch, "WG1: One.\n\nWG3: Three.\n")
    assert any("gap" in e for e in errors)
    _, errors = _rules_repo(tmp_path, monkeypatch, "WG1: One.\n\nWG1: Again.\n")
    assert any("duplicate" in e for e in errors)
    _, errors = _rules_repo(tmp_path, monkeypatch, "WG1: One.\n\nDWG2: Wrong.\n")
    assert any("prefix" in e for e in errors)


def test_rule_must_start_and_end_on_its_own_line(tmp_path, monkeypatch):
    _, errors = _rules_repo(tmp_path, monkeypatch, "WG1: One.\nWG2: Two.\n")
    assert any("own line" in e for e in errors)


def test_dangling_rule_reference_is_rejected(tmp_path, monkeypatch):
    mod = _load_script()
    anchors, errors = _rules_repo(tmp_path, monkeypatch, "WG1: One.\n", extra_ref="See WG9.\n")
    assert not errors
    monkeypatch.setattr(mod, "REPO", tmp_path)
    errors = mod.collect_references(mod.scan_files(), anchors)
    assert len(errors) == 1 and "WG9" in errors[0]


def _glossary_repo(tmp_path, monkeypatch, rows):
    mod = _load_script()
    _write(tmp_path, "docs/spec/a.md", "---\naspect: ALPHA\n---\n\n## S-ALPHA-1: A\n\n### REQ-ALPHA-1: R\n")
    head = "# Glossary\n\n| Term | Gloss | Defined in |\n| --- | --- | --- |\n"
    _write(tmp_path, "docs/spec/Glossary.md", head + rows)
    monkeypatch.setattr(mod, "REPO", tmp_path)
    anchors, errors = mod.collect_anchors(mod.scan_files())
    assert not errors
    return mod.check_glossary(anchors)


def test_glossary_rows_with_defining_anchor_pass(tmp_path, monkeypatch):
    assert _glossary_repo(tmp_path, monkeypatch, "| Alpha | the first | REQ-ALPHA-1 |\n| Beta | second | S-ALPHA-1 |\n") == []


def test_glossary_duplicate_term_and_missing_anchor_are_rejected(tmp_path, monkeypatch):
    errors = _glossary_repo(tmp_path, monkeypatch, "| Alpha | a | REQ-ALPHA-1 |\n| alpha | b | REQ-ALPHA-1 |\n")
    assert any("duplicate term" in e for e in errors)
    errors = _glossary_repo(tmp_path, monkeypatch, "| Alpha | a | nowhere |\n")
    assert any("defining anchor" in e for e in errors)
    errors = _glossary_repo(tmp_path, monkeypatch, "| Zed | a | REQ-ALPHA-1 |\n| Alpha | a | REQ-ALPHA-1 |\n")
    assert any("alphabetical" in e for e in errors)


# phuse-fixture: end
