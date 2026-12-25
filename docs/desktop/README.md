# GSMR Analyzer: desktop application

Version 0.1.0, **Desktop Preview**. An offline Windows application that shows fictional radio and protocol events, to explain ideas from this research. It has no radio input, no capture import and no network code.

| Document | Content |
|---|---|
| [Installation, English](installation-en.md) | Download, checksum, installation, data folder, removal |
| [Installation, Hebrew](installation-he.md) | The same in Hebrew |
| [Architecture](architecture.md) | Parts, threads, data, event format, adapter for the RF/DSP laboratory, design decisions |
| [Validation report](validation-report.md) | What was tested, on which system, with which result; measurements; known limitations |

Developers start with [apps/desktop/README.md](../../apps/desktop/README.md).

## What is real and what is not

| Shown in the application | Status |
|---|---|
| Events, trains, cells, groups, times, levels | Synthetic. A generator makes them from a seed. |
| Message names `DEMO_...` and their bytes | Fictional teaching format DEMO-TLV. Not a GSM, GSM-R or ETCS format. |
| Spectrum and waterfall | Illustrative curves on a relative scale, "dB (sim)". Not calibrated and not a measurement. |
| "Verified GSM-R facts" in the inspector | Statements from [requirements.json](../../standards/requirements.json) with status `VERIFIED_PRIMARY`, shown with ID, source, clause and class |
| "Open questions" in the inspector | Entries of the [question list](../../research/questions/open-questions.md) and requirements with conflicting sources |

## Screenshots

Taken by the self-test of the application (`--self-test`). They are not mock-ups. The [validation report](validation-report.md) says on which system.

| | |
|---|---|
| Main window ![Main window in English](screenshots/01-dashboard-english.png) | Hebrew ![Main window in Hebrew](screenshots/09-dashboard-hebrew.png) |
| Inspector, expert mode ![Inspector in expert mode](screenshots/04-inspector-expert.png) | Replay ![Replay of a stored experiment](screenshots/07-replay.png) |
| Statistics ![Statistics](screenshots/05-statistics.png) | Comparison ![Comparison of two experiments](screenshots/08-compare.png) |
| Settings ![Settings in English](screenshots/11-settings-english.png) | Settings in Hebrew ![Settings in Hebrew](screenshots/12-settings-hebrew.png) |
