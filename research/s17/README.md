# S17: independent QA of Desktop Analyzer 0.5.0

Independent review of the schedule reader, the fixture window, LAB LIVE, recording and replay, and the Windows packaging. All input is synthetic: temporary CSV and JSONL files, the bundled fixtures, and the SIMULATION source of the RF window. No radio device or network was used, and no file outside `research/s17/` was changed.

| | |
|---|---|
| Base branch | `feature/desktop-analyzer-s14-v0.5` |
| Base commit | `88c38680db7c0e9d963a059e91a76ec6501f8c50` |
| Work branch | `research/s17-replay-qa` |
| Result | 0 Critical, 3 High, 11 Medium, 7 Low |

## Contents

| Deliverable | File |
|---|---|
| Hebrew executive summary and handoff | [executive-summary-he.md](executive-summary-he.md) |
| Prioritized bug register | [bug-register.md](bug-register.md) |
| Performance benchmark report | [performance-report.md](performance-report.md) |
| Recommended fixes, with a tested prototype | [recommended-fixes.md](recommended-fixes.md), [proposed-fixes.patch](proposed-fixes.patch) |
| Tests that pass | `tests/passing/` (88) |
| Failing regression tests | `tests/defects/` (33, for 21 defects) |
| Measurement tools, raw results, pictures | `tools/`, `results/`, `evidence/` |

## Reproduce

Python 3.12. Run everything from the repository root.

```bash
python -m pip install -r apps/desktop/requirements/dev.txt psutil
```

On Linux without a display, and for the same conditions as in the report:

```bash
export QT_QPA_PLATFORM=offscreen
```

The whole suite (about 45 s). Expected: 88 passed, 33 xfailed.

```bash
python -m pytest -q research/s17/tests
```

The failures themselves. Expected: 33 failed, each with a sentence that says what is wrong.

```bash
python -m pytest -q --runxfail research/s17/tests/defects
```

One defect, here S17-01:

```bash
python -m pytest -q --runxfail research/s17/tests/defects -k test_01
```

Benchmarks (about 1, 2 and 1 minutes) and the long run (17 minutes). Close other programs first. Each writes a file in `results/`.

```bash
python research/s17/tools/bench_reader.py
```

```bash
python research/s17/tools/bench_gui.py
```

```bash
python research/s17/tools/replay_clock_probe.py
```

```bash
python research/s17/tools/soak.py
```

Pictures and layout measurements at a scale of 150 %:

```bash
QT_SCALE_FACTOR=1.5 python research/s17/tools/layout_probe.py research/s17/evidence
```

To try the prototype, use a copy of the repository:

```bash
git apply research/s17/proposed-fixes.patch
```

## How the suite reports defects

Defect tests are marked `xfail(strict=True, raises=AssertionError)`. An ordinary run stays usable, no failure is hidden, and the run fails as soon as a defect is gone but its mark is not. Without Qt or Python 3.12 the S17 tests are not collected, so the foundation checks do not need Qt. No existing test was changed.

The workflows of the repository do not run this suite with Qt. "Desktop application (Windows)" runs only `apps/desktop/tests`.

## Coverage

| Area of the assignment | Passing tests | Defects |
|---|---|---|
| CSV reading, delayed and partial writes, end of file | `test_s17_reader.py` | S17-01, S17-06, S17-14, S17-17 |
| Invalid and truncated input | `test_s17_reader.py`, `test_s17_sources.py` | S17-04, S17-05, S17-15, S17-18 |
| Pause, resume, reset, recovery | `test_s17_player.py`, `test_s17_sources.py` | S17-06, S17-10, S17-16 |
| Repeated events and order | `test_s17_reader.py`, `test_s17_sources.py` | S17-07 |
| Time stamps | `test_s17_player.py` | S17-03, S17-05, S17-19 |
| RF metadata, verdict changes | `test_s17_player.py` | S17-08 |
| Export | `test_s17_player.py`, `test_s17_sources.py` | S17-09, S17-11 |
| Responsiveness, memory, windows | `test_s17_player.py`, [performance report](performance-report.md) | S17-02 |
| UTF-8, Hebrew, high DPI | `test_s17_layout_packaging.py`, `test_s17_reader.py` | S17-13 |
| Packaging and dependencies | `test_s17_layout_packaging.py` | S17-12, S17-20, S17-21 |

## Checks that were run

| Check | Result |
|---|---|
| All tests of the base commit with Qt, before this work | 3394 passed, 13 skipped |
| S17 suite | 88 passed, 33 xfailed |
| `tools/validate_repo.py` | no problems found |
| `simulations/run_all.py --check` | results match |
| Package built on Linux with the project's recipe, in a copy | 310 MB, ZIP 120.8 MB |
| Self-test of that packaged program | all 12 steps passed |
| CI of the base commit, "Desktop application (Windows)" (read, not run) | 4 of 4 jobs succeeded |

## Assumptions and residual risks

- **No Windows machine was available.** Everything here ran on Linux with an offscreen display. Windows is covered only by the CI of the base commit. File sharing on Windows (S17-06) is an inference.
- An offscreen display does not show the cost of a real graphics driver or a real high-DPI monitor. Scaling was tested with `QT_SCALE_FACTOR` 1, 1.25, 1.5 and 2.
- Screen readers were not tested.
- The RSP1B source was not started, as the assignment requires.
- The longest run lasted 17 minutes. Behaviour over hours is not known.
- A later branch, `feature/desktop-analyzer-s14-v0.6`, appeared during the work. The findings are about 0.5.0. The tests were run once on `b6f48bc` of that branch: all 88 passing tests pass, and 32 of the 33 defect tests still fail (S17-11 is corrected). New functions of 0.6 were not reviewed.
