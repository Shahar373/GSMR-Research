"""The expected results must not come from the decoder under test."""

import ast
import subprocess
import sys
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent
PACKAGE = HOME / "s16audit"


def imports(path: Path) -> set[str]:
    out = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            out |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            out.add(node.module.split(".")[0])
    return out


def test_only_the_adapter_uses_the_decoder():
    users = {p.name for p in [*PACKAGE.glob("*.py"), *(HOME / "tools").glob("*.py")] if "railproto" in imports(p)}
    assert users == {"adapter.py"}


def test_no_network_no_radio():
    allowed = {"__future__", "argparse", "ast", "collections", "concurrent", "copy", "csv", "dataclasses", "functools", "hashlib", "io", "itertools", "json",
               "pathlib", "random", "re", "sys", "s16audit", "railproto"}  # fmt: skip
    for p in PACKAGE.glob("*.py"):
        assert imports(p) <= allowed, p.name


def test_expectations_work_without_the_decoder():
    """The oracle gives a result in a process in which railproto cannot be imported."""
    code = ("import sys; sys.modules['railproto'] = None\n"
            "from s16audit import oracle, inventory\n"
            "n = sum(bool(oracle.expect(e.data, e.kind, e.bit_length, e.session_version).verdicts) for e in inventory.load())\n"
            "print(n)")  # fmt: skip
    r = subprocess.run([sys.executable, "-c", code], cwd=HOME, capture_output=True, text=True, check=True)
    assert r.stdout.strip() == "1077"
