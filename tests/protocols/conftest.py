"""Make the S3 packages importable without any file in the repository root."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for folder in ("simulations/protocols", "tools/protocols"):
    sys.path.insert(0, str(ROOT / folder))
