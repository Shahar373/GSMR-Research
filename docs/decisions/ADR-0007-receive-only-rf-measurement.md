# ADR-0007: General-purpose, receive-only RF measurement with physical SDR hardware

**Status:** accepted 2026-12-26 for RSP1B measurements in the isolated laboratory. See [ADR-0008](ADR-0008-lab-broadcast.md) for the separate broadcast scope.

**Context.** [ADR-0002](ADR-0002-synthetic-only.md) allows no interface to SDR hardware (item 4) and says that a change needs the owner's separate review. The owner has an SDRplay RSP1B and asked for a real-time measurement subsystem with it. A spectrum analyser measures power over frequency. It does not need a receiver for any radio system, so the purpose of ADR-0002 can be kept while item 4 is narrowed.

**Decision.**

1. One exception to item 4: the package `apps/rf` may read an SDR receiver, only to measure spectra: levels, frequencies, bandwidth, noise and their course over time.
2. Receive only. The adapter contains no call that transmits. The supply voltage at the antenna connector stays off.
3. Samples stay in memory and are discarded after the transform. They are not written to disk and not offered through the interface. Only spectra can be recorded.
4. No demodulation, synchronisation, burst detection, channel decoding, identification of a network or a device, and no presets for railway or other operational networks. A tool that does this needs its own decision; this one gives no basis for it.
5. Measured, simulated and replayed data are labelled in every frame and on every picture. The program never changes the source by itself.
6. Levels are dBFS. dBm may be shown only with calibration data that were validated and are kept with the result.
7. The library of the manufacturer is not distributed. Automated tests use a stand-in library and no hardware.
8. Recordings and reports from hardware are not committed, and results from hardware are not evidence for a statement about GSM-R.
9. Items 1, 2, 3 and 5 of ADR-0002 remain in force for the whole repository. Item 4 remains in force for everything outside `apps/rf`. The simulations continue to accept only their own input.

**Consequences.**

- The application needs Python packages beyond NumPy. They are listed in `apps/rf/requirements` and do not affect the foundation ([ADR-0004](ADR-0004-stdlib-and-numpy.md)).
- The rules in items 2, 3, 5 and 7 are checked by tests in `apps/rf/tests` as far as a test can check them. Item 4 depends on review.
- The user is responsible for the law on radio reception where the device is used.
