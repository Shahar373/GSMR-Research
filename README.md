# GSMR-Research

Research on GSM-R, the digital radio system of European railways, and on its successor FRMCS. The aim is a reference from which an engineer can learn the system without reading every standard first, and in which every statement can be traced to its source.

[עברית](README_HE.md)

The consolidated branch is `main`. [Desktop Analyzer 0.7.2](docs/desktop/README.md) provides RF measurements and separate offline ETCS inspection. It does not decode ETCS from live radio.

- [Research status](RESEARCH_STATUS.md) and [standards](standards/)
- [Desktop source](apps/desktop/), [RF tools](apps/rf/) and [decoder](decoder/)
- [Simulations](simulations/), [DSP review](research/s15/), [decoder audit](research/s16/), [replay QA](research/s17/) and [S19 lab](research/s19/)

## GSM-R in one minute

GSM-R is GSM, frozen at Release 1999, with three additions. **Services:** group calls, priorities, calling a role ("driver of train X") and an emergency call that reaches every train in an area within seconds. **Radio requirements:** its own band beside the public one, high coverage probability on every 100 m of track, operation up to 500 km/h. **Train control:** a data link between the train and the radio block centre for ETCS. The radio network is not trusted for safety; the ETCS layers above it are.

## Reading order

| If you want | Read |
|---|---|
| An overview | [Technical report](docs/00-foundation/technical-report.md) |
| The system | [History](docs/01-architecture/01-history-and-motivation.md), [network](docs/01-architecture/02-network-architecture.md), [voice](docs/01-architecture/03-voice-services.md), [data and ETCS](docs/01-architecture/04-data-and-etcs-architecture.md), [availability and roaming](docs/01-architecture/05-availability-interoperability-roaming.md), [FRMCS](docs/01-architecture/06-migration-and-frmcs.md) |
| GSM-R beside TETRA and DMR | [Comparison matrix](docs/01-architecture/07-comparison-matrix.md) |
| The air interface | [Spectrum](docs/02-rf-physical-layer/01-spectrum.md), [TDMA](docs/02-rf-physical-layer/02-tdma-structure-and-bursts.md), [GMSK](docs/02-rf-physical-layer/03-gmsk.md), [synchronisation](docs/02-rf-physical-layer/04-synchronisation.md), [coding](docs/02-rf-physical-layer/05-channel-coding.md), [channel and speed](docs/02-rf-physical-layer/06-channel-and-mobility.md), [link budget and interference](docs/02-rf-physical-layer/07-link-budget-and-interference.md), [handover](docs/02-rf-physical-layer/08-handover-and-mobility-performance.md) |
| Logical channels and group calls on the air | [Report](docs/03-logical-channels/technical-report.md), [channels](docs/03-logical-channels/01-channel-catalogue.md), [combinations](docs/03-logical-channels/02-channel-combinations.md), [services step by step](docs/03-logical-channels/03-services-step-by-step.md), [notification](docs/03-logical-channels/04-notification.md), [group channel](docs/03-logical-channels/05-group-channel.md), [classification](docs/03-logical-channels/06-classification.md) |
| Which later corrections apply to GSM-R | [Change requests](docs/00-foundation/change-request-applicability.md) |
| The ETCS decoder and the voice laboratory | [Protocol decoder](docs/protocol-decoder/README.md), [validation](docs/protocol-decoder/validation-report.md), [capabilities](docs/protocol-decoder/capability-matrix.md) |
| Which document says what | [Standards landscape](docs/00-foundation/standards-landscape.md), [catalogue](standards/README.md) |
| How far to trust this | [Critical review](docs/00-foundation/critical-review.md), [second review](docs/00-foundation/independent-review-2.md), [corrections](docs/00-foundation/correction-log.md), [discrepancies](docs/00-foundation/discrepancies.md), [source quality](docs/00-foundation/source-quality-assessment.md) |
| What a term means | [Glossary](docs/references/glossary.md) |
| What comes next | [Roadmap](ROADMAP.md), [open questions](research/questions/open-questions.md) |

## Checks

Python 3 with NumPy and pytest is enough. The first command checks links, data files, IDs, citations and diagrams; the second the calculations; the third repeats all simulations.

```bash
python3 tools/validate_repo.py
```

```bash
python3 -m pytest -q
```

```bash
python3 simulations/run_all.py --check
```

## Limits

Public standards, theory and synthetic data only. No interception, no live signals, no security circumvention, no transmission. The binding rules are in [CLAUDE.md](CLAUDE.md).

The standards themselves belong to their publishers and are not included.
