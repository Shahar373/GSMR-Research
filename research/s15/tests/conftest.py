"""The S15 package lives outside the installed code; its tools are plain scripts."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
for p in (HERE, HERE / "tools"):
    if str(p) not in sys.path:
        sys.path.append(str(p))
