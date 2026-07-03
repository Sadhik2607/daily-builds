"""Unit tests for the IaCGuard CLI exit-code / --fail-on gate behavior."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from iacguard.cli import main  # noqa: E402

SAMPLES_ROOT = Path(__file__).resolve().parents[1] / "samples"


def test_fail_on_never_always_returns_zero(capsys):
    code = main([str(SAMPLES_ROOT / "vulnerable"), "--fail-on", "never"])
    assert code == 0


def test_fail_on_high_fails_on_vulnerable_samples(capsys):
    code = main([str(SAMPLES_ROOT / "vulnerable"), "--fail-on", "high"])
    assert code == 1


def test_fail_on_high_passes_on_secure_samples(capsys):
    code = main([str(SAMPLES_ROOT / "secure"), "--fail-on", "high"])
    assert code == 0


def test_missing_path_returns_error_code(capsys):
    code = main(["/nonexistent/path/does-not-exist"])
    assert code == 2
