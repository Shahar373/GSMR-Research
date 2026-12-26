"""S15 imports neither the code under review nor anything outside the standard library, apart from NumPy in one tool and the tests."""

import ast
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent


def imports(path):
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            yield from (a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and not node.level:
            yield node.module.split(".")[0]


def test_reference_uses_the_standard_library_only():
    for path in (HERE / "s15ref").glob("*.py"):
        assert set(imports(path)) <= set(sys.stdlib_module_names), path


def test_tools_import_nothing_else():
    for path in (HERE / "tools").glob("*.py"):
        extra = set(imports(path)) - set(sys.stdlib_module_names) - {"s15ref"}
        assert extra <= ({"numpy"} if path.name == "reproduce_tie.py" else set()), path


def test_reference_needs_no_network_or_process():
    for path in (HERE / "s15ref").glob("*.py"):
        assert not set(imports(path)) & {"socket", "urllib", "http", "subprocess", "ctypes", "random", "time"}, path
