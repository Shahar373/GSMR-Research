"""Shared plotting style and output handling for the experiments."""

from __future__ import annotations

import json
import re
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BASE = Path(__file__).resolve().parents[1]
INK, INK2, GRID = "#191919", "#666666", "#e4e4e4"
# Fixed categorical order; a series keeps its slot across related figures.
BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN, VIOLET, RED = (
    "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647")
CAT = [BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN, VIOLET, RED]
SEQ = ["#84b9f3", "#519ced", "#257de0", "#1b64be", "#0e3d7e"]  # ordered light to dark
MARK = ["o", "s", "^", "D", "v", "P", "X", "*"]

plt.rcParams.update({
    "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
    "font.family": "DejaVu Sans", "font.size": 9, "text.color": INK,
    "axes.edgecolor": "#9c9c9c", "axes.labelcolor": INK2, "axes.linewidth": 0.8,
    "axes.titlesize": 10, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "axes.titlecolor": INK, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.7, "axes.axisbelow": True,
    "xtick.color": INK2, "ytick.color": INK2, "lines.linewidth": 1.8, "lines.markersize": 5.5,
    "legend.frameon": False, "legend.fontsize": 8, "svg.hashsalt": "rfdsplab", "svg.fonttype": "path",
})


class Output:
    """Collects figures and numbers of one experiment and writes them out."""

    def __init__(self, name, cfg, root=BASE):
        self.name, self.cfg, self.root = name, cfg, Path(root)
        self.results, self.figures = {}, []

    def figure(self, rows=1, cols=1, size=(8.2, 4.6), **kw):
        fig, ax = plt.subplots(rows, cols, figsize=size, layout="constrained", **kw)
        return fig, ax

    def save(self, fig, slug, title, shows, assumptions, status):
        """Write PNG and SVG with title, assumptions and status on the figure."""
        w, h = fig.get_size_inches()
        text = f"Assumptions: {assumptions}\nStatus: {status}, HARDWARE_NOT_TESTED"
        lines = sum((textwrap.wrap(p, int(w * 15.5)) for p in text.split("\n")), [])
        foot = (0.145 * len(lines) + 0.12) / h
        head = 0.46 / h
        fig.get_layout_engine().set(rect=(0.005, foot, 0.99, 1 - foot - head))
        fig.text(0.012, 1 - 0.10 / h, title, fontsize=12, fontweight="bold", va="top", color=INK)
        fig.text(0.012, 0.06 / h, "\n".join(lines), fontsize=7.5, color=INK2, va="bottom", linespacing=1.3)
        for ext in ("png", "svg"):
            folder = self.root / "figures" / ext
            folder.mkdir(parents=True, exist_ok=True)
            meta = {"Date": None} if ext == "svg" else {"Software": None}
            fig.savefig(folder / f"{slug}.{ext}", dpi=170, metadata=meta)
        _stable_ids(folder / f"{slug}.svg")
        plt.close(fig)
        self.figures.append({"slug": slug, "title": title, "shows": shows,
                             "assumptions": assumptions, "status": status, "experiment": self.name})

    def write(self):
        folder = self.root / "results"
        folder.mkdir(parents=True, exist_ok=True)
        payload = {"experiment": self.name, "config": self.cfg, "results": self.results,
                   "figures": self.figures}
        text = json.dumps(payload, indent=1, sort_keys=True, default=_plain)
        (folder / f"{self.name}.json").write_text(text + "\n")
        return payload


def _stable_ids(path):
    """Renumber clip-path ids, which Matplotlib may derive from memory addresses."""
    names = {}
    text = re.sub(r'(?<=url\(#)p[0-9a-f]{10}(?=\))|(?<=<clipPath id=")p[0-9a-f]{10}(?=")',
                  lambda m: names.setdefault(m.group(), f"clip{len(names)}"), path.read_text())
    path.write_text(text)


def _plain(v):
    if isinstance(v, np.ndarray):
        return [_plain(x) for x in v]
    if isinstance(v, np.bool_):
        return bool(v)
    if isinstance(v, np.integer):
        return int(v)
    if isinstance(v, (np.floating, float)):
        return float(f"{float(v):.10g}")  # stable text across tiny library differences
    raise TypeError(type(v))


def errorbars(ax, x, est, color, marker, label=None):
    """Monte Carlo points with their confidence intervals."""
    y = np.array([e.rate for e in est])
    lo = y - np.array([e.ci_low for e in est])
    hi = np.array([e.ci_high for e in est]) - y
    ok = y > 0
    ax.errorbar(np.asarray(x)[ok], y[ok], yerr=[lo[ok], hi[ok]], fmt=marker, color=color, ms=5.5,
                mec="white", mew=0.7, elinewidth=1.2, capsize=2.5, label=label, zorder=4)


def note(ax, x, y, text, **kw):
    """Direct label in text ink."""
    opts = dict(fontsize=8, color=INK2)
    opts.update(kw)
    ax.annotate(text, (x, y), **opts)
