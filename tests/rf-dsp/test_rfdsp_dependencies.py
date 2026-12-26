"""ADR-0005: scientific packages stay inside the laboratory. Needs only pytest, so it also runs in the foundation environment."""

import ast
import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
REQ = REPO / "requirements"
LAB_ONLY = {"scipy", "matplotlib"}
DEVELOPMENT = {"pytest", "jsonschema"}
CODE = [p for d in ("simulations", "tools", "tests", "research") if (REPO / d).is_dir()
        for p in sorted((REPO / d).rglob("*.py"))]
OUTSIDE = [p for p in CODE if "rf-dsp" not in p.relative_to(REPO).parts]


def imports(path):
    names = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            names.add(node.module.split(".")[0])
    return names


def pins(path):
    """Exact pins for Python 3.12 or later in a requirements file, following -r includes."""
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#")[0].strip()
        if line.startswith("-r "):
            for name, version in pins(path.parent / line[3:].strip()).items():
                assert out.setdefault(name, version) == version, f"{name} pinned twice"
        elif line and not line.endswith('python_version < "3.12"'):
            name, version = re.fullmatch(r'([a-z0-9-]+)==([\w.]+)(?:; python_version >= "3.12")?', line).groups()
            assert out.setdefault(name, version) == version, f"{name} pinned twice"
    return out


@pytest.mark.parametrize("path", OUTSIDE, ids=lambda p: str(p.relative_to(REPO)))
def test_code_outside_the_laboratory_does_not_import_it_or_its_packages(path):
    assert not imports(path) & (LAB_ONLY | {"rfdsplab", "experiments"})


def test_foundation_runtime_needs_numpy_only():
    runtime = [p for p in OUTSIDE if p.relative_to(REPO).parts[:2] in {("simulations", "gsmr_lab"), ("simulations", "run_all.py")}]
    assert runtime
    third_party = set().union(*map(imports, runtime)) - set(sys.stdlib_module_names) - {"gsmr_lab"}
    assert third_party == {"numpy"} == set(pins(REQ / "foundation.txt"))


def test_laboratory_needs_only_its_manifest():
    lab = [p for p in CODE if p.relative_to(REPO).parts[1] == "rf-dsp"]
    third_party = set().union(*map(imports, lab)) - set(sys.stdlib_module_names) - {"rfdsplab", "experiments"}
    assert third_party == set(pins(REQ / "rf-dsp/requirements.txt")) == {"numpy", "pytest"} | LAB_ONLY


def test_manifests_agree():
    dev, full = pins(REQ / "dev.txt"), pins(REQ / "full.txt")
    assert set(dev) == DEVELOPMENT
    assert full == pins(REQ / "foundation.txt") | pins(REQ / "rf-dsp/requirements.txt") | dev
