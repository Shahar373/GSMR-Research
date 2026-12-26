# S17 recommended fixes

No production file was changed. S17-11 is already corrected in `feature/desktop-analyzer-s14-v0.6`. The patch is for 0.5.0 and was not applied to 0.6. [proposed-fixes.patch](proposed-fixes.patch) is a prototype that was tested only in a copy of the base commit. It is meant as a starting point for S14, not for merging without review.

## Result of the prototype

| Check in the patched copy | Result |
|---|---|
| Existing desktop tests | 127 passed |
| Existing tests of the rest of the repository | 3279 passed, 13 skipped |
| S17 passing tests | 88 passed |
| S17 defect tests | 27 of 33 now pass; 6 still fail |

The 6 that still fail belong to S17-13, S17-16, S17-17 and S17-21. They need texts or a decision and are not in the patch.

A first version of the S17-07 change rejected a valid event that followed a damaged line with the same number. The existing test `test_bad_lines_are_counted_and_do_no_harm` found it, and the patch now compares only with accepted numbers.

## Order of work

| Step | Fix | Size | In the patch |
|---|---|---|---|
| 1 | S17-02: `self.events.setUniformRowHeights(True)` | 1 line | yes |
| 2 | S17-01: keep the last line that was read, compare it before reading on, and take the file identity from the open handle | small | yes |
| 3 | S17-03: start the axis at the first event, leave out empty seconds of long gaps, give the slider a unit that fits 31 bits | small | yes |
| 4 | S17-11, S17-09: use `_atomic` of `core/export.py`, add a `run_state` column | small | yes |
| 5 | S17-06: accept a read error for a limited time | small | yes |
| 6 | S17-08: export sequence, centre frequency, sample rate, gain reduction and LNA state | small | yes |
| 7 | S17-04, S17-05, S17-07: limits for numbers and time stamps, a list of open gaps | medium | yes |
| 8 | S17-10: let the current row follow the playback | small | yes |
| 9 | S17-12, S17-20: add the three paths and the version | small | yes |
| 10 | S17-21: write the installation guides for the present version and let the build fail if the versions differ | texts | no |
| 11 | S17-14, S17-15, S17-18, S17-19: hints, row numbers and strict formats | small | yes, English only for errors |
| 12 | S17-13, S17-16, S17-17: Hebrew texts, right-to-left layout, a question before unsaved rows are dropped, a notice for rows after the end | medium | no |

## Points to decide

- **S17-01.** The patch compares only the last line that was read. A new file with the same line at the same place is still accepted. A running hash of the whole consumed part is complete, but needs reading the file again. For at most 10,000 short rows that is affordable, though not at every tick.
- **S17-06.** The patch counts 50 polls, which is 5 seconds at 10 per second and 50 seconds at 1 per second. A limit in seconds would be better.
- **S17-08.** The patch makes a level traceable. It does not remove levels of the old tuning. To do that, compare the frame with the current receiver setting and leave the value empty until they agree.
- **S17-07.** The patch rejects repeated numbers. A separate counter for repeated events would tell more, but it changes the status display.
- **S17-05.** The patch accepts up to one day ahead. The same limit should hold in `utc_text`, for experiments that were already recorded.

## After a fix

The defect tests are strict: when a defect is gone, its test makes the run fail until the `@defect` mark is removed. Move the test to `tests/passing/` then.
