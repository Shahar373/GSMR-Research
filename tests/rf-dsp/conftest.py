"""Make the laboratory importable without installation, and skip it where its optional packages are absent."""

import sys
from importlib.util import find_spec
from pathlib import Path

import pytest

SIM = Path(__file__).resolve().parents[2] / "simulations" / "rf-dsp"
if str(SIM) not in sys.path:
    sys.path.insert(0, str(SIM))

# ADR-0005: SciPy and Matplotlib belong to this laboratory only, so the foundation test run must work without them.
MISSING = [name for name in ("scipy", "matplotlib") if find_spec(name) is None]
RUNS_WITHOUT_THEM = {"test_rfdsp_dependencies.py"}


class SkippedModule(pytest.Module):
    """Stands in for a test file and reports a skip instead of an import error."""

    def collect(self):
        pytest.skip(f"RF/DSP laboratory not installed: {', '.join(MISSING)} missing (requirements/rf-dsp/requirements.txt)",
                    allow_module_level=True)


def pytest_pycollect_makemodule(module_path, parent):
    if MISSING and module_path.name not in RUNS_WITHOUT_THEM:
        return SkippedModule.from_parent(parent, path=module_path)
    return None
