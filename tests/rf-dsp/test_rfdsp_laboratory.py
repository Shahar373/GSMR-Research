"""The laboratory as a whole: reproducibility, regression, completeness, isolation."""

import ast
import hashlib
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SIM = REPO / "simulations" / "rf-dsp"
RUNNER = REPO / "tools" / "rf-dsp" / "run_experiments.py"
OWNED = [SIM, REPO / "tools" / "rf-dsp", REPO / "tests" / "rf-dsp"]
STATUS = {"ANALYTICALLY_VERIFIED", "SIMULATION_VERIFIED", "REFERENCE_VERIFIED", "NOT_VALIDATED", "HARDWARE_NOT_TESTED"}

from experiments import ORDER  # noqa: E402


@pytest.fixture(scope="session")
def rerun(tmp_path_factory):
    """One fresh run of every experiment, outside the repository tree."""
    out = tmp_path_factory.mktemp("lab")
    subprocess.run([sys.executable, str(RUNNER), "--output", str(out)], check=True, capture_output=True, timeout=600)
    return out


def close(a, b, path=""):
    """Recursive comparison with a tolerance for library and CPU differences."""
    if isinstance(a, dict):
        assert a.keys() == b.keys(), path
        for k in a:
            close(a[k], b[k], f"{path}/{k}")
    elif isinstance(a, list):
        assert len(a) == len(b), path
        for i, (x, y) in enumerate(zip(a, b)):
            close(x, y, f"{path}[{i}]")
    elif isinstance(a, float) and isinstance(b, float):
        assert a == b or math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-9), f"{path}: {a} != {b}"
    else:
        assert a == b, f"{path}: {a!r} != {b!r}"


@pytest.mark.parametrize("name", ORDER)
def test_results_reproduce_the_committed_values(rerun, name):
    old = json.loads((SIM / "results" / f"{name}.json").read_text())
    new = json.loads((rerun / "results" / f"{name}.json").read_text())
    assert old["config"] == json.loads((SIM / "configs" / f"{name}.json").read_text())
    close(old, new, name)


def test_figures_are_byte_identical_between_runs(rerun, tmp_path):
    """Second run of two quick experiments with one worker: scheduling must not matter."""
    subprocess.run([sys.executable, str(RUNNER), "--output", str(tmp_path), "--jobs", "1",
                    "--only", "e01_waveforms", "e10_link_budget"], check=True, capture_output=True, timeout=300)
    files = sorted(p for p in (tmp_path / "figures").rglob("*.*"))
    assert len(files) == 16
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    for p in files:
        assert digest(p) == digest(rerun / p.relative_to(tmp_path)), p.name


def test_seed_changes_random_results(rerun, tmp_path):
    """A result that ignored its seed would pass every reproducibility check."""
    from experiments.common import Output
    import importlib
    cfg = json.loads((SIM / "configs" / "e10_link_budget.json").read_text())
    cfg["seed"] += 1
    out = Output("e10_link_budget", cfg, tmp_path)
    importlib.import_module("experiments.e10_link_budget").run(cfg, out)
    out.write()
    a = json.loads((tmp_path / "results" / "e10_link_budget.json").read_text())["results"]["track_coverage"]
    b = json.loads((rerun / "results" / "e10_link_budget.json").read_text())["results"]["track_coverage"]
    assert [x["simulated"] for x in a] != [x["simulated"] for x in b]
    assert [x["theory"] for x in a] == [x["theory"] for x in b]


def all_figures():
    return [f for n in ORDER for f in json.loads((SIM / "results" / f"{n}.json").read_text())["figures"]]


def test_every_figure_is_complete():
    figs = all_figures()
    assert len({f["slug"] for f in figs}) == len(figs) == 40
    catalog = (REPO / "docs" / "rf-dsp" / "07-visual-catalog.md").read_text()
    for f in figs:
        for ext in ("png", "svg"):
            assert (SIM / "figures" / ext / f"{f['slug']}.{ext}").stat().st_size > 5000
        assert f["title"] and f["assumptions"] and f["shows"] and set(re.split(r",\s*", f["status"])) <= STATUS
        assert f["slug"] in catalog and f["title"] in catalog
    on_disk = {p.stem for p in (SIM / "figures" / "png").glob("*.png")}
    assert on_disk == {f["slug"] for f in figs}


def test_configs_carry_unique_seeds():
    seeds = [json.loads((SIM / "configs" / f"{n}.json").read_text())["seed"] for n in ORDER]
    assert len(set(seeds)) == len(seeds) and all(isinstance(s, int) for s in seeds)


def sources():
    return [p for root in OWNED for p in root.rglob("*.py")]


def test_offline_and_hardware_free():
    """Only the standard library, the numerical stack and the laboratory are imported."""
    allowed = {"numpy", "scipy", "matplotlib", "pytest", "rfdsplab", "experiments"}
    banned = {"socket", "ssl", "http", "urllib", "ftplib", "smtplib", "ctypes", "serial"}
    for path in sources():
        for node in ast.walk(ast.parse(path.read_text())):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else (
                [node.module] if isinstance(node, ast.ImportFrom) and node.level == 0 else [])
            for top in {n.split(".")[0] for n in names}:
                assert top not in banned, f"{path.name} imports {top}"
                assert top in allowed or top in sys.stdlib_module_names, f"{path.name} imports {top}"


def test_no_unseeded_randomness():
    pattern = re.compile(r"np\.random\.(?!Generator|SeedSequence|default_rng\()\w+|default_rng\(\)|(?m:^\s*import random)")
    for path in sources():
        if path.name != Path(__file__).name:
            assert not pattern.search(path.read_text()), path.name


# --- documentation -------------------------------------------------------------------

DOCS = [p for d in ("docs", "research", "requirements", "simulations", "tests", "tools")
        for p in (REPO / d / "rf-dsp").rglob("*.md")]


def anchors(path):
    text = re.sub(r"^```.*?^```", "", path.read_text(), flags=re.S | re.M)
    heads = re.findall(r"^#{1,6} +(.+?) *$", text, re.M)
    return {re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-") for h in heads}


@pytest.mark.parametrize("doc", DOCS, ids=lambda p: str(p.relative_to(REPO)))
def test_links_resolve(doc):
    for target in re.findall(r"\]\(([^)\s]+)\)", re.sub(r"`[^`\n]*`", "", doc.read_text())):
        if re.match(r"[a-z]+:", target):
            continue
        name, _, frag = target.partition("#")
        dest = (doc.parent / name).resolve() if name else doc
        assert dest.exists(), target
        assert not frag or frag in anchors(dest), target


def test_traceability_names_existing_checks():
    text = (REPO / "requirements/rf-dsp/requirements.md").read_text() + (REPO / "docs/rf-dsp/06-derivations.md").read_text()
    named = set(re.findall(r"`(test_\w+)`", text))
    code = "".join(p.read_text() for p in (REPO / "tests" / "rf-dsp").glob("*.py"))
    assert len(named) > 40
    assert not {n for n in named if f"def {n}(" not in code}
