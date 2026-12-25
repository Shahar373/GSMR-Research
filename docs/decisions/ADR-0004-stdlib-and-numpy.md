# ADR-0004: Python with NumPy only

**Status:** accepted, 2026-12-25

**Context.** The owner uses Windows, Linux and Raspberry Pi 5. Research code should still run in ten years.

**Decision.** Simulations use Python 3 and NumPy. Repository tools use only the standard library. Tests use pytest.

**Consequences.** Some functions, such as the Bessel function, are written out and tested. There are no plots; results are stored as JSON.
