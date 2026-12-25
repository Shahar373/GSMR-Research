"""Make the laboratory importable without installation."""

import sys
from pathlib import Path

SIM = Path(__file__).resolve().parents[2] / "simulations" / "rf-dsp"
if str(SIM) not in sys.path:
    sys.path.insert(0, str(SIM))
