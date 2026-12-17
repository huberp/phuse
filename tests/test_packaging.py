"""Packaging contract: a default installation loads the default model (REQ-EMBEDDINGS-1)."""

from pathlib import Path


def test_core_dependencies_load_the_default_model():
    pyproject = (Path(__file__).resolve().parents[1] / "pyproject.toml").read_text()
    core = pyproject.split("[project.optional-dependencies]")[0]
    assert "onnxruntime>=" in core
    assert "tokenizers>=" in core
    assert "\nonnx = [" not in pyproject
