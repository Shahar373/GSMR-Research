# ADR-0005: SciPy and Matplotlib in the optional RF/DSP laboratory

**Status:** proposed, 2026-12-25. The owner has approved the direction; it takes effect when it is merged. Amends the scope of [ADR-0004](ADR-0004-stdlib-and-numpy.md) and does not replace it. The text of ADR-0004 is unchanged.

**Context.** ADR-0004 says that simulations use NumPy only and that there are no plots. Its reasons still hold: the code should run on Windows, Linux and a Raspberry Pi 5, and still run in ten years. The RF/DSP laboratory was commissioned separately, with figures and statistical validation as deliverables. It uses SciPy for special functions, integration, exact confidence intervals and distribution tests, and Matplotlib for 40 figures. Read literally, ADR-0004 forbids it.

**Decision.**

1. ADR-0004 keeps applying to the foundation: `simulations/gsmr_lab`, `simulations/run_all.py` and the repository tools. Their runtime stays NumPy or the standard library.
2. SciPy and Matplotlib are allowed only under `simulations/rf-dsp`, `tests/rf-dsp` and `tools/rf-dsp`.
3. The dependency goes one way. No code outside the laboratory imports the laboratory, SciPy or Matplotlib.
4. The laboratory keeps its own pinned manifest, `requirements/rf-dsp/requirements.txt`.
5. Pytest and jsonschema are for development and validation. No model imports them.
6. Without the optional packages the laboratory tests are skipped with a stated reason. They do not fail the foundation test run.

Any further package, or use of these packages elsewhere, needs its own decision.

**Alternatives considered.**

| Option | Why not |
|---|---|
| Rewrite the laboratory for NumPy only | Special functions and exact intervals would have to be written and proven again, which adds risk and no knowledge. Figures would be lost |
| Allow SciPy and Matplotlib everywhere | Gives up the reason for ADR-0004 without a need in the foundation |
| Supersede ADR-0004 | Its decision remains right for the foundation; only its reach was too wide |
| Move the laboratory to another repository | Separates the models from the documents and questions they answer |

**Consequences.**

- There are three environments: foundation, laboratory, full validation. See [requirements](../../requirements/README.md).
- "There are no plots" in ADR-0004 now describes the foundation only.
- A foundation test run without the optional packages reports skipped laboratory files. Only the full environment validates everything, so a green foundation run is not a statement about the laboratory.
- The laboratory needs Python 3.12 or later because of its pinned NumPy. The foundation also runs on 3.11.
- SciPy and Matplotlib age faster than plain NumPy code. If they stop installing, the committed results, figures and documents remain readable and the foundation is unaffected.
- `tests/rf-dsp/test_rfdsp_dependencies.py` enforces points 1 to 5 in every environment.
- Raspberry Pi 5 and Windows were not tested for the laboratory.
