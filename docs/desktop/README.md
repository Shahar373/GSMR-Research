# GSMR Analyzer: desktop application

Version 0.7.2, **Laboratory Preview**. Use Laboratory → ETCS fixture inspector to inspect the bundled examples, select fields or click bits. Use Laboratory → RF measurements for the RSP1B (vendor API 3.15 required). The LIVE RF selector opens the same separate measurement window. The main event table continues to show its original data source. No signal is passed into the offline decoder.

**עברית** — בתפריט מעבדה פותחים את מפענח דוגמאות ETCS או את חלון מדידות הרדיו. בחירת שדה מדגישה את הביטים שלו. המדידות אינן מפוענחות כהודעות רכבת. נדרש אימות עם מקלט פיזי.

Screenshots and validation reports below refer to the original 0.1.0 standalone preview.

| Document | Content |
|---|---|
| [Installation, English](installation-en.md) | Download, checksum, installation, data folder, removal |
| [Installation, Hebrew](installation-he.md) | The same in Hebrew |
| [Architecture](architecture.md) | Parts, modes and sources, delivery, threads, data, event format, adapter for the RF/DSP laboratory, design decisions |
| [Proposed ADR-0008](proposed-adr-0007-live-sources.md) | What LIVE RF and LAB LIVE would change in the project rules; waits for the owner |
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

## 0.3 lab walkthrough

1. Laboratory → RF experiments opens ten saved S2 results and forty figures. The wavelength and maximum Doppler estimate changes independently. This view does not rerun simulations.
2. Optionally start a measurement in the RF window. Keep that window open.
3. In ETCS fixture inspector choose RADIO, BALISE, LOOP or ALL. Step once or play at 1–10 examples per second. Select a row to pause and inspect bits. Changing filters resets the table. Export CSV before resetting or closing.
4. The first example is at scenario second zero. Host UTC is sampled on each tick. Parse time excludes rendering. Timer cadence depends on GUI load. UL/DL comes from the example message type. Examples are independent and do not represent a train journey.
5. RF columns describe only the most recent displayed streaming frame from the selected source within one second. CSV includes age, incomplete, clipping and overload flags. Blank RF columns indicate no eligible frame. Coincidence does not establish a relationship between a signal and a message.

**עברית** — במעבדה פתח את מפענח ETCS, בחר RADIO ולחץ על הרצה. בחירת שורה עוצרת את הנגן ומציגה את הביטים. ייצא CSV לפני החלפת מסנן או סגירה. הכיוון שייך לדוגמה. מדידת עוצמה נפרדת תופיע רק אם חלון המדידות מציג נתון עדכני.

## 0.4 external schedule

In the fixture inspector choose 10× then CSV → ETCS. Choose a local CSV exported by this version to repeat its case order at the selected rate. The app recalculates verdicts and measures fresh RF levels if available. It ignores recorded times and RF columns. Export before changing inputs. Reset returns to normal playback.

For a live demo from the repository run `python apps/desktop/tools/schedule_demo.py trial.csv` with a new filename. Choose this file in the inspector and press Enter in the terminal. Expect 30 rows in about six seconds. Python is needed for this demo producer only.

A simulator can append UTF-8 CSV lines under the header `index,sample,fixture`. Use consecutive zero-based indices and copy sample number and matching ID from a 0.4 export. Flush each newline. Finish with END on its own line or last=1 in an optional last column. Without an end marker the reader waits for more rows. Limit 10,000 events and 4096 bytes per row. The timer polls one line per tick, so faster producers build backlog. This input selects bundled cases only. It cannot import new telegrams.

**עברית** — בחרו מהירות 10× ולחצו על CSV → ETCS כדי לפתוח קובץ שהופק בגרסה 0.4. סדר הדוגמאות נשמר. הזמנים ומדידות הרדיו נמדדים מחדש. איפוס מחזיר למצב הרגיל.

## 0.5 S14 laboratory controls

Open the ETCS inspector. RF measurements and Experiments reopen the existing companion windows. RF samples counts events with an eligible independent snapshot. Flagged counts such events with any of incomplete, clipping or overload set. Several events may share a frame. No device starts automatically.

Export a run and choose the file under CSV → ETCS. Compared counts rows with an earlier verdict. CHANGED means that the current verdict differs from the CSV text. For pre-0.7 files MATCH covers verdict only. Neither authenticates the file nor compares field values. Missing verdicts leave comparison blank. Waiting indicates that the next full row is pending. ERROR stops the schedule.

**עברית** — בחלון הפענוח מופיעים מוני מדידות ואזהרות. בטעינת קובץ קודם, העמודה Replay משווה רק את החלטת המפענח לכל דוגמה. המדידות נלקחות מחדש.

[Independent work briefs](s14-handoff.md)

## 0.6 recorded timing

Export CSV in the fixture inspector, then use Recorded timing to select a completed desktop export from 0.4 onwards. The first event starts immediately. Later events use the gaps between host UTC stamps, including original pauses. Current playback pauses freeze the remaining wait. Step skips the wait for one event. Reset restores fixed speed. Timing is approximate and limited by UI load. The time column shows the target. RF snapshots and verdicts are measured again. The export uses atomic file replacement.

The reader checks the complete file before replacing the current table. It requires a final last=1 row, matching fixture IDs and indices, timezone-aware nondecreasing timestamps, gaps up to 24 hours, at most 10000 events, 4096 bytes per line and 16 MiB total. Use CSV → ETCS for an append-only source.

**עברית** — ייצאו ריצה ל־CSV ובחרו ״תזמון מקורי״ כדי לשחזר את מרווחי הזמן בין האירועים. ההפעלה מתחילה מהאירוע הראשון. עמודת הזמן מציגה את זמן היעד. מדידות הרדיו נלקחות מחדש.

## 0.7 integrated preview

The [integration notes](integration-07.md) track S15, S16 and S17 against Desktop 0.6. The original research reports describe their 0.5 baseline.

**עברית** — בייצוא חדש נשמרים מזהה התוכן וטביעת השדות. בטעינה חוזרת CHANGED מציין שינוי בהחלטה או בשדות. בקובץ ישן ללא טביעת שדות נבדקת רק ההחלטה. עמודת run_state מציינת ריצה מלאה, חלקית או שנעצרה בשגיאה. יש לייצא לפני איפוס, החלפת מסנן או סגירה.

## 0.7.1 • S18 stream check

Open Laboratory → RF measurements. Start SIMULATION or your existing authorized bench input and wait until it streams. In the RF window choose Help → 30-second stream check. Keep settings fixed. Wait for completion, then save the JSON before closing the dialog. Close and reopen the check to run again. Closing the dialog does not stop the receiver.

**עברית** — פתחו מעבדה ← מדידות RF. הפעילו הדמיה או את מקור הבדיקה במעבדה. בחלון המדידות בחרו עזרה ← בדיקת יציבות ל־30 שניות. אל תשנו הגדרות במהלך הבדיקה. בסיום שמרו את הדוח לפני סגירת החלון.

The interval starts with the first performance update. Counts are differences between engine reports. Clipping, overload and incomplete counts cover only frames delivered to the display. Frames replaced in the display queue are separate from lost samples. NO_FLAGS means no monitored flags in this interval. This is not calibration or proof of hardware identity. The source field records the selected input, even for a driver stand-in. REPLAY is excluded. A stop, source or configuration change, counter reset or telemetry gap over three seconds interrupts the check. JSON omits device serial, local paths, tuned frequency, IQ and spectrum data. Keep diagnostic exports outside the repository.

## 0.7.2 • S19 lab engine integration

Open Laboratory → GSM-R test engines. Choose a bundled example. Switching examples invokes its own parser or model. The ETCS, RF and DSP buttons reopen the full tools. This preview does not receive or decode BCCH, identify live cells or derive ETCS or voice from RF.

| Selection | Source and result |
|---|---|
| UUIE · EIRENE | TS 102 610 functional-number example and nested EIRENE digit interpretation |
| GSM Full Rate | TS 100 961 homing parameter packing and unpacking only |
| Named scenarios | Synthetic event sequences, service priorities and parsed example numbers |
| ETCS | One packaged example per RADIO, LOOP and BALISE container. Open ETCS for all fixtures |
| DEMO-TLV | Fictional desktop frame |
| libgsm · PCM | Generated vowels encoded and decoded locally if libgsm is installed. Unavailable is a supported result. The Windows bundle does not ship libgsm |

**עברית** — בתפריט מעבדה בחרו מנועי בדיקה GSM-R. החלפת דוגמה מפעילה את המנוע המתאים. דוגמאות האיתות, הקול וה־ETCS עצמאיות. המסך אינו מזהה תאים מהאנטנה. בדיקת השמע דורשת ספריית libgsm מקומית.
