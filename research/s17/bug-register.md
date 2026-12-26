# S17 bug register: Desktop Analyzer 0.5.0

Base commit `88c38680db7c0e9d963a059e91a76ec6501f8c50`. Paths without a folder are in `apps/desktop/gsmr_analyzer/`. No production file was changed.

Every entry has at least one failing regression test in [test_s17_defects.py](tests/defects/test_s17_defects.py). Test names start with the number: S17-01 is `test_01_...`. How to run one: [README](README.md#reproduce).

**Version 0.6.** The same tests were also run on `feature/desktop-analyzer-s14-v0.6` at `b6f48bc`. S17-11 is corrected there. All other defects are still present.

## Severity

| Class | Meaning here | Entries |
|---|---|---|
| Critical | Data loss or a crash in ordinary use without a way around it, or a breach of the synthetic-only limits | 0 |
| High | Wrong data without a notice, or the window stops responding, under conditions a user can meet | 3 |
| Medium | Wrong or missing information, a run that ends for good, or a broken release check; a way around exists | 11 |
| Low | Unclear or incomplete behaviour with little effect on results | 7 |

The order inside a class is the order of user impact.

## Register

| No. | Class | Defect | Where |
|---|---|---|---|
| S17-02 | High | Playback slows down with every row and cannot hold 10 per second in a long run | `ui/fixture_run.py:74` |
| S17-01 | High | A schedule written anew in place is mixed with the old one without a notice | `ui/schedule.py:21-28` |
| S17-03 | High | An experiment with one distant time stamp cannot be opened normally | `core/stats.py:59`, `ui/timeline.py:200` |
| S17-06 | Medium | A momentary read error ends the run for good | `ui/schedule.py:21` |
| S17-08 | Medium | RF levels are stored without frequency, bandwidth, gain or sequence | `ui/fixture_run.py:15-33` |
| S17-09 | Medium | The export of a failed or partial run looks complete | `ui/fixture_run.py:222` |
| S17-11 | Medium | A failed save destroys the older file | `ui/fixture_run.py:231` |
| S17-07 | Medium | LAB LIVE: repeated events are not noticed, reordered ones are counted as lost | `sources/lab.py:167-169` |
| S17-05 | Medium | LAB LIVE: one impossible time stamp blocks the whole export | `sources/lab.py:184`, `core/export.py:37` |
| S17-04 | Medium | LAB LIVE: one very large number ends the source for good | `sources/lab.py:70`, `sources/lab.py:152` |
| S17-10 | Medium | The Tab key pauses playback and jumps to the first row | `ui/fixture_run.py:78` |
| S17-21 | Medium | The packaged installation guides describe version 0.1.0 | `docs/desktop/installation-en.md`, `installation-he.md` |
| S17-12 | Medium | A change of bundled code does not start the package check | `.github/workflows/desktop-windows.yml` |
| S17-13 | Low | The fixture window is only partly in Hebrew | `ui/fixture_run.py:75`, `ui/laboratory.py:60`, `ui/laboratory.py:78` |
| S17-15 | Low | Errors do not name the row, and some show an internal Python text | `ui/schedule.py:42` |
| S17-14 | Low | A last row without a line end waits for ever without a hint | `ui/schedule.py:31` |
| S17-16 | Low | Attaching a file drops unsaved rows without a question | `ui/fixture_run.py:93` |
| S17-17 | Low | Rows after `last=1` are ignored without a notice | `ui/schedule.py:50` |
| S17-18 | Low | The sample column accepts `0_1`, ` +1` and Arabic digits | `ui/schedule.py:45` |
| S17-19 | Low | `host_utc` has two formats | `ui/fixture_run.py:196` |
| S17-20 | Low | One runtime dependency has no fixed version | `apps/desktop/requirements/runtime.txt` |

## High

### S17-02: playback slows down with every row

- **Effect.** At a requested 10 per second the window played 10.0 per second at 100 rows, 5.5 at 5,100 and 3.0 at 9,800. In the long run with all windows open the speed fell from about 1,700 rows on, and 6,413 of 10,000 rows were played in 17 minutes. From about 2,000 to 4,000 rows one repaint takes more than the 100 ms between two events. One processor is then full and the window reacts only between repaints. No event is lost and the order stays right.
- **Cause.** With the application's style sheet, `QTreeWidget` asks every row for its height again after each new row. The same table without the style sheet does not do this.
- **Evidence.** [results/gui.json](results/gui.json), [performance report](performance-report.md#gui-playback). With `setUniformRowHeights(True)`, set only by the benchmark, a repaint costs about 5 ms at every size.

### S17-01: a schedule written anew in place is mixed with the old one

- **Effect.** After 5 rows of one file the reader continues with rows 6 to 10 of another. The rows, the comparison and the export look like one valid run.
- **Condition.** The second file has the same inode (`open(path, "w")` does this), is not shorter than the part already read, and has a line boundary at the same offset. A second producer with samples of equal name length is enough. A shorter file or another inode is noticed.
- **Cause.** Only device, inode and size are compared. The part already read is never checked.

### S17-03: one distant time stamp makes an experiment unusable

- **Effect.** Opening the recorded experiment computes one value for each second from zero to the last event.

| Last event | Longest stop of the window | Errors |
|---|---|---|
| the same day | 0.1 s | 0 |
| 1 day | 0.2 s | 0 |
| 10 days | 1.3 s | 0 |
| 40 days | 5.3 s | 3 `OverflowError` |
| `start_utc_us` 0 | request for 13.4 GiB | 5, among them `MemoryError` |

- **Condition.** A LAB LIVE producer with a wrong clock, or with `"start_utc_us": 0` as in the format description at the top of `sources/lab.py`. The bundled producer sends the present time and is not affected.
- **Evidence.** [results/replay-clock.json](results/replay-clock.json). The last case ran under a memory limit of 6 GiB on purpose. What happens without the limit was not tried.

## Medium

### S17-06: a momentary read error ends the run

The file is away during one poll and comes back unchanged. The run is in the error state and cannot continue; attaching again starts at row 0. On Windows a program that opens the file exclusively should have the same effect. That is an inference from how Windows shares files and was **not tested on Windows**.

### S17-08: RF levels without their tuning

A row holds `band_dbfs` and its age, but no centre frequency, sample rate, gain or frame sequence. In the RF window's SIMULATION source a row stored directly after a change of +50 MHz held the level of the old frequency (age 47 ms), while the setting showed the new one. A frame of the new frequency came after about 171 ms. The run and its export cannot show which tuning a level belongs to.

### S17-09: the export of a failed run looks complete

A run that stopped on a damaged row 3 exports two rows, and the second has `last=1`. A finished run ends the same way. The file can even be attached again as a valid, complete schedule.

### S17-11: a failed save destroys the older file

The target is opened for writing directly. When the disk refused after 300 bytes, the message appeared, but the earlier file was gone. The export of the main window does this correctly with a temporary file.

### S17-07: repeated and reordered LAB LIVE events

Numbers 1, 2, 3, 2, 3, 4 give 6 events and no counter shows it. Numbers 1, 2, 5, 3, 6 report 4 missing; only number 4 is. One huge number makes the missing counter meaningless.

### S17-05: an impossible time stamp blocks the export

Stamps up to 2^62 µs are accepted. One of them makes both exports fail with "year 148108 is out of range", so no event can be exported. A stamp one year ahead also moves every later event to that time, because time never goes back.

### S17-04: one very large number ends the source

A heartbeat or `start_utc_us` of 10^400 raises `OverflowError`, which the reader does not expect. The source becomes FAILED. Other damaged lines are counted as rejected and the source goes on.

### S17-10: the Tab key stops playback

When the keyboard focus enters the table, Qt selects row 0. The window takes that for a click, pauses, and shows the first sample. This affects everyone who works with the keyboard.

### S17-21: installation guides of another version

`packaging/build.py:143` copies both guides into the package. They name files of 0.1.0. They also state that the application does not receive radio, while 0.5 contains the RF window with an RSP1B source.

### S17-12: missing paths in the workflow

The package contains `decoder/`, `apps/rf/` and `simulations/rf-dsp/`. A pull request that changes only these does not start "Desktop application (Windows)". Other workflows test the parts, but not the package.

## Low

- **S17-13.** Table headers and error messages are English only, labels are laid out left to right, headers are aligned right over cells aligned left, one full stop is on the wrong side, and "Bits [start, end)" is cut in both languages. Pictures: [Hebrew](evidence/fixture-window-he-1.png), [English](evidence/fixture-window-en-1.png).
- **S17-15.** A short row gives "zip() argument 2 is shorter than argument 1". A blank line is fatal too. Neither names the row.
- **S17-14.** The state is the same as while waiting for a producer. A file with only CR line ends and an empty file look the same way.
- **S17-16.** The user guide tells the user to export first; the window does not.
- **S17-17.** The run shows DONE although the file has more rows.
- **S17-18.** `int()` accepts these texts. The fixture name must still match, so a wrong sample is unlikely.
- **S17-19.** The fraction is left out when the microseconds are exactly 0, about once in a million rows.
- **S17-20.** `colorama` comes in through another package. Versions have no hashes, and the version of Inno Setup is not fixed.

## Observations that are not defects

- The reader delivers one row per timer tick, so 10,000 rows need at least 16.7 minutes at 10 per second. This is documented.
- The packaged self-test covers one step of the ETCS window, not a CSV schedule.
- A fixture run that was not exported is lost if the program is killed. Recordings of the main window are recovered; this was tested.
- `rf_snapshot` compares with the wall clock, so a step of the system clock hides RF values for that time.
- The validation report in `docs/desktop/` is about 0.1.0.
- [ADR-0002](../../docs/decisions/ADR-0002-synthetic-only.md) allows no interface to radio hardware, and 0.5 contains an RSP1B source. The exception for it, [ADR-0007](../../docs/decisions/ADR-0007-receive-only-rf-measurement.md), has the status "proposed" and says that it takes effect only when the owner accepts it. This is for the owner to decide. This work did not start that source.
