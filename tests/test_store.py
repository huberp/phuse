import subprocess
import sys
from pathlib import Path


def test_store():
    script = Path(__file__).resolve().parent.parent / "scripts" / "check_store.py"
    result = subprocess.run(
        [sys.executable, str(script)], capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr
