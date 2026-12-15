import subprocess
import sys
from pathlib import Path


def test_anchors():
    script = Path(__file__).resolve().parent.parent / "scripts" / "check_anchors.py"
    result = subprocess.run(
        [sys.executable, str(script)], capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr
