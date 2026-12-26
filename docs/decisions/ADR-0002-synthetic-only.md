# ADR-0002: Synthetic inputs only, and no GSM receiver

**Status:** accepted, 2026-12-25. Changing it needs the owner's separate review.

**Amended by:** [ADR-0006](ADR-0006-offline-application-decoder.md), accepted by the owner on 2026-12-25: an offline decoder for the plaintext application layer of ETCS. Everything else here is unchanged.

**Lab exceptions, 2026-12-26:** [ADR-0007](ADR-0007-receive-only-rf-measurement.md) and [ADR-0008](ADR-0008-lab-broadcast.md) apply only to the approved isolated lab.

**Context.** The project is limited to education and standards research. Railway radio is safety-relevant infrastructure.

**Decision.**

1. Simulations and tools accept only inputs that they generate themselves, or published conformance vectors.
2. The repository contains encoders and structural analysis of GSM coding, but **no decoding chain** for GSM logical channels.
3. Generic algorithms (an equaliser, a Viterbi search) may be studied on random symbols that do not follow GSM channel formats.
4. No interface to SDR hardware, sample files or network captures.
5. Identifiers in examples are fictional.

**Consequences.** Receiver performance is discussed through theory and specified limits, not through an implementation. Phase 9 must work with synthetic messages at the message level.
