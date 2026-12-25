# Validation report of the desktop application

GSMR Analyzer 0.1.0, Desktop Preview. Commit `94978f593f62fb1a31c509e8ec383e7bc11afde0`, [workflow run 51828196244](https://github.com/Shahar373/GSMR-Research/actions/runs/51828196244), 2026-12-25.

This report is about the software. The application shows fictional data, so nothing here says that a radio or protocol model is correct.

## Where it was tested

| System | What ran there |
|---|---|
| Windows Server 2025 (GitHub runner), from source | All tests, measurements, build of the packages |
| Windows Server 2022 and 2025 (fresh GitHub runners) | Only the finished files: checksums, portable version, installer. No repository was checked out, and Python and Git were not on the path. |
| Linux in a container, from source, without a display | All tests, measurements, regression tests of the research foundation |

**Not tested:** Windows 10 or 11 desktops, real monitors, two monitors, touch, screen readers, long operation over days, real laboratory programs, radio hardware. The project had no such machines. Windows Server 2022 and 2025 are close to Windows 10 and 11, but not the same.

## Tests

| Set | Result |
|---|---|
| Desktop tests, Linux | 119 passed |
| Desktop tests, Windows | 118 passed on a 1920x1080 screen. The case with a window of 2560x1400 was left out there, because Windows limits a window to the screen. It passed on the same machine with a virtual screen. |
| Tests of the foundation with those desktop tests that need no Qt | 110 passed, 1 skipped (it needs Qt and runs in the set above) |
| `tools/validate_repo.py` and `simulations/run_all.py --check` | no problems, results match |

| Area | Covered by the tests |
|---|---|
| Scenarios | Reproducible in any step size; same seed, same bytes |
| Demo format | Round trip, damaged frames, limits |
| Sources | Bounded queue, back pressure, counted drops, order between threads, recovery after a loss, end after a final failure, refusal of false origins, no data without a source |
| LAB LIVE | Missing file, late header, silence, restart of the producer (also under the same session name), gaps, invalid lines, missing declarations, a producer in its own process |
| LIVE RF | No driver included; display and recovery with a fake device; power and quality figures of a computed tone; measurements cannot be stored |
| Interface | Four modes, start, pause, stop, layouts, both languages, filters, sorting, freeze, buffer limit, inspector and byte views, window sizes |
| History | Restart, interruption, migration from the first version, damaged and newer files, deletion, provenance, export |
| Rules | No network, radio, import or process code; same keys in both languages; no statement is cited that the repository does not have |

## Finished packages

The built-in tour (`--self-test`) runs 11 steps through the real window and takes the screenshots.

| Machine | Package | Windows version | Scaling | Steps passed |
|---|---|---|---|---|
| windows-2022 | portable | Windows-2022Server-10.0.20348-SP0 | 1.0 | 11 of 11 |
| windows-2022 | portable-125 | Windows-2022Server-10.0.20348-SP0 | 1.25 | 11 of 11 |
| windows-2022 | portable-150 | Windows-2022Server-10.0.20348-SP0 | 1.5 | 11 of 11 |
| windows-2022 | installed | Windows-2022Server-10.0.20348-SP0 | 1.0 | 11 of 11 |
| windows-2025 | portable | Windows-2025Server-10.0.26100-SP0 | 1.0 | 11 of 11 |
| windows-2025 | portable-125 | Windows-2025Server-10.0.26100-SP0 | 1.25 | 11 of 11 |
| windows-2025 | portable-150 | Windows-2025Server-10.0.26100-SP0 | 1.5 | 11 of 11 |
| windows-2025 | installed | Windows-2025Server-10.0.26100-SP0 | 1.0 | 11 of 11 |

On both machines the workflow also checked that

- the files match their SHA-256 sums; the installer reports "not signed"
- the application starts and closes in the normal way, and its log contains no error
- all its own libraries come from its own folder
- the portable version, in a path with a space and Hebrew letters, writes only beside itself
- the silent installation for one user, an update over it and the removal work, and the experiments stay after the removal

## Measurements

One run each, on shared cloud machines with 4 processors. Earlier runs of the workflow took up to about twice as long for the same step, so read the numbers as orders of magnitude. The Linux values were measured shortly before the last correction of the laboratory feed. In brackets: the longest time in which the window did not react.

| Action | Windows, 10,000 events | Windows, 100,000 events | Linux, 100,000 events |
|---|---|---|---|
| Create the events | 0.12 s | 1.11 s | 2.25 s |
| Insert into the table, in batches of 1000 | 0.08 s (16 ms) | 0.79 s (19 ms) | 1.47 s (39 ms) |
| Filter by direction | 0.01 s (11 ms) | 0.04 s (18 ms) | 0.10 s (29 ms) |
| First text search | 0.07 s (19 ms) | 0.62 s (20 ms) | 1.20 s (37 ms) |
| Same search again | 0.00 s (11 ms) | 0.04 s (18 ms) | 0.09 s (30 ms) |
| Sort by endpoint | 0.01 s (11 ms) | 0.11 s (106 ms) | 0.16 s (165 ms) |
| Change the language | 0.06 s (49 ms) | 0.14 s (62 ms) | 0.27 s (181 ms) |
| Save the experiment | 0.06 s (20 ms) | 1.09 s (15 ms) | 0.98 s (18 ms) |
| Open the experiment | 0.12 s (67 ms) | 1.03 s (105 ms) | 1.61 s (128 ms) |
| Jump in the replay, median of 100 | 28 ms | 28 ms | 44 ms |
| Jump in the replay, longest | 51 ms | 36 ms | 74 ms |
| CSV export | 0.07 s | 0.67 s | 1.70 s |
| Memory of the process | 257 MB | 372 MB | 321 MB |
| Size of the history file | 3 MB | 32 MB | 32 MB |
| Spectra per second in a replay at 10x | 22 | 22 | 25 |

| Real-time delivery | Windows | Linux |
|---|---|---|
| **Simulation**, busiest scenario at 10x with recording: events per second | 1001 | 1004 |
| Speed reached | 9.97x | 9.98x |
| Time in the queue, median and longest | 25 and 51 ms | 13 and 30 ms |
| Longest time without reaction | 25 ms | 51 ms |
| Processor use, 1.00 is one processor | 0.53 | 0.88 |
| **LAB LIVE**: events per second from another thread | 1000 | 1000 |
| From the producer's time stamp to the table: median, 99 %, longest | 44, 82, 87 ms | 39, 69, 77 ms |
| Events lost or invalid | 0 and 0 | 0 and 0 |

The delay does not include the time until the screen shows the picture. No targets had been set, so the numbers are a record and not a pass mark.

## Implemented and incomplete

| Subject | State |
|---|---|
| SIMULATION, REPLAY | complete |
| LAB LIVE | complete for DEMO-TLV frames through a file. Tried only with the built-in producer and with test programs. |
| LIVE RF | **no driver**. Mode, interface, display, quality figures and recovery exist and were tested with a fake device. It waits for the decision on the [proposed ADR-0008](proposed-adr-0007-live-sources.md). |
| `IMPORTED` | reserved word, no import |
| S2 models | not connected. The interface `RadioAdapter` exists and is used by one model. |
| S7 parsers | not connected. The place for them exists, the mapping does not. |
| History, comparison, export, two languages, layouts, settings | complete |
| Windows packages | complete, not signed |

## Known limitations

- Windows may warn before the first start, because the files are not signed. The installation guides explain the check of the SHA-256 sum.
- The panels keep their left and right positions in Hebrew. Their content is mirrored. Qt does not mirror docks.
- Sorting 100,000 events and changing the language stop the window for a moment, see the table.
- Waterfall and spectrum of a replay are computed again from the stored parameters. A LAB LIVE experiment has none.
- The declarations of a laboratory feed cannot be verified by the application.
- Two builds of the same commit were not compared bit for bit.
- The repository has no licence file, so the terms of use of the application itself are open. The licences of the libraries are included.
