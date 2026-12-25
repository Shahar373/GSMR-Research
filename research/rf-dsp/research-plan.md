# S2 research plan: RF, DSP and propagation

| Item | Value |
|---|---|
| Session | S2 (RF engineering, DSP, propagation, synthetic simulation) |
| Branch | `research/rf-dsp-laboratory` |
| Owned paths | `docs/rf-dsp/`, `research/rf-dsp/`, `simulations/rf-dsp/`, `tests/rf-dsp/`, `tools/rf-dsp/`, `requirements/rf-dsp/` |
| Plan date | 2026-12-25 |

## Starting condition

The remote repository held no commits when this session began, so there was no
`main` to branch from. The research branch is therefore a root branch. Nothing
in this branch creates or edits a shared root file.

Later the same day another session pushed `research/phase-0-2-foundation`. It has
its own root commit and became the default branch. Its documents were read for
the cross-check in the handoff; none was changed.

## Questions to answer

1. Why does a railway mobile system favour a partial-response, constant-envelope
   continuous-phase modulation, and what does that choice cost in distance and
   intersymbol interference?
2. Which propagation models are defensible for a railway in the 0.4-2 GHz range,
   and which are routinely used outside their stated validity?
3. What does train speed change physically, and which of those changes matter
   for a narrowband link as opposed to a wideband one?
4. How do noise, interference, fading and hardware impairments combine into a
   receiver performance figure?

## Method

| Stage | Output | Evidence rule |
|---|---|---|
| A. Primary sources | `research/rf-dsp/source-catalog.md` | Each source records whether the full text was opened, and which clause was used |
| B. Theory | `docs/rf-dsp/01` to `06` | Every equation defines its symbols and units; derived results are marked as derived |
| C. Laboratory | `simulations/rf-dsp/rfdsplab` | Closed forms and simulators are separate functions so that one can test the other |
| D. Validation | `tests/rf-dsp` | Analytical identity, published table, or statistical test with a stated tolerance |
| E. Experiments | `simulations/rf-dsp/experiments` | JSON configuration, fixed seed, machine-readable result, figure |
| F. Integration | `docs/rf-dsp/09-handoff.md` | Interfaces, open questions, limitations |

## Scope boundary

The laboratory contains generic waveforms, random payloads and fictional
parameters. It does not contain standardised training sequences, burst
structures, channel acquisition, message decoding, SDR interfaces, live-signal
file readers, real site data or operational frequency plans. Published
standards are cited for theory only.

## Validation labels

| Label | Meaning in this work |
|---|---|
| `ANALYTICALLY_VERIFIED` | Checked against a closed form or an independent derivation, by an automated test |
| `SIMULATION_VERIFIED` | A simulator reproduces the analytical or reference result inside a stated interval |
| `REFERENCE_VERIFIED` | Equation or value compared with the text of the cited source, which was opened |
| `NOT_VALIDATED` | Plausible and documented, but not checked by any of the above |
| `HARDWARE_NOT_TESTED` | No RF hardware was involved. This applies to everything in this branch |
