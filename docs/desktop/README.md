# GSMR Analyzer: desktop application

Version 0.1.0, **Desktop Preview**. An offline Windows application for looking at radio and protocol events as they happen, to explain ideas from this research. It has four modes: LIVE RF, LAB LIVE, REPLAY and SIMULATION. This version has no driver for radio hardware, so LIVE RF is empty. There is no capture import and no network code.

| Document | Content |
|---|---|
| [Installation, English](installation-en.md) | Download, checksum, installation, data folder, removal |
| [Installation, Hebrew](installation-he.md) | The same in Hebrew |
| [Architecture](architecture.md) | Parts, modes and sources, delivery, threads, data, event format, adapter for the RF/DSP laboratory, design decisions |
| [Proposed ADR-0007](proposed-adr-0007-live-sources.md) | What LIVE RF and LAB LIVE would change in the project rules; waits for the owner |
| [Validation report](validation-report.md) | What was tested, on which system, with which result; measurements; known limitations |

Developers start with [apps/desktop/README.md](../../apps/desktop/README.md).

## What is real and what is not

| Shown in the application | Status |
|---|---|
| Provenance of every event and plot | `SIMULATED`, `LAB_GENERATED` or `REPLAYED`. `MEASURED` is reserved for LIVE RF, `IMPORTED` is not used. |
| Events, trains, cells, groups, times, levels | Synthetic. A generator makes them from a seed, or a laboratory program sends demo frames. |
| Message names `DEMO_...` and their bytes | Fictional teaching format DEMO-TLV. Not a GSM, GSM-R or ETCS format. |
| Spectrum and waterfall | Illustrative curves on a relative scale, "dB (sim)". Not calibrated and not a measurement. |
| "Verified GSM-R facts" in the inspector | Statements from [requirements.json](../../standards/requirements.json) with status `VERIFIED_PRIMARY`, shown with ID, source, clause and class |
| "Open questions" in the inspector | Entries of the [question list](../../research/questions/open-questions.md) and requirements with conflicting sources |

## Screenshots

Taken by the self-test of the application (`--self-test`). They are not mock-ups. Only the data folder in the settings picture is an example path. The [validation report](validation-report.md) says on which system.

| | |
|---|---|
| Main window ![Main window in English](screenshots/01-dashboard-english.png) | Hebrew ![Main window in Hebrew](screenshots/09-dashboard-hebrew.png) |
| Inspector, expert mode ![Inspector in expert mode](screenshots/04-inspector-expert.png) | Replay ![Replay of a stored experiment](screenshots/07-replay.png) |
| Statistics ![Statistics](screenshots/05-statistics.png) | Comparison ![Comparison of two experiments](screenshots/08-compare.png) |
| LAB LIVE ![Laboratory feed](screenshots/14-lab-live.png) | LIVE RF without a device ![LIVE RF without a device](screenshots/15-live-rf.png) |
| Settings ![Settings in English](screenshots/11-settings-english.png) | Settings in Hebrew ![Settings in Hebrew](screenshots/12-settings-hebrew.png) |
