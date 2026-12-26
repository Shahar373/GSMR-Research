"""One or more failing regression tests for every entry of the bug register. Each states the behaviour that is expected.

They are marked ``xfail(strict=True)``: an ordinary run reports them as "xfailed", and the run FAILS as soon as one of them
passes, so a correction cannot go unnoticed. To see the failures themselves use ``--runxfail``. Only an AssertionError counts
as the known defect; any other exception is reported as a failure of the test.
"""

import contextlib
import csv
import re
import statistics
import subprocess
import sys
import time
from importlib import metadata

import pytest
import s17lib as lib


def defect(number: int, severity: str):
    return pytest.mark.xfail(strict=True, raises=AssertionError, reason=f"S17-{number:02d} ({severity})")


@contextlib.contextmanager
def no_error(what: str):
    try:
        yield
    except Exception as e:
        raise AssertionError(f"{what}: {type(e).__name__}: {e}") from e


def samples(run):
    return [r["sample"] for r in run.rows]


def choose_output(monkeypatch, path):
    from PySide6.QtWidgets import QFileDialog

    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(lambda *a, **k: (str(path), "")))


# ---- High


@defect(1, "High")
def test_01_a_file_written_anew_in_place_does_not_continue_the_old_run(run, make, recs, monkeypatch):
    """Same path, same inode, same or larger size: open(path, "w") of a second producer or a spreadsheet."""
    length = len(recs[129].fixture_id)
    same = [r.no for r in recs if len(r.fixture_id) == length and 100 <= r.no <= 999]
    first, second = same[:10], same[10:20]
    lib.attach(run, make(first), monkeypatch)
    lib.pump(run, 6)
    assert samples(run) == first[:5]
    make(second, end="END\n")
    lib.pump(run)
    assert run.status == "error" or samples(run) in (first[:5], second), f"5 rows of one file and {len(run.rows) - 5} of the other, without any notice"


@defect(2, "High")
def test_02_the_cost_of_a_row_does_not_grow_with_the_table(run, make, qtbot, monkeypatch):
    from PySide6.QtWidgets import QApplication

    lib.attach(run, make([i % 900 for i in range(2600)]), monkeypatch)
    run.timer.stop()
    run.advance()

    def median_ms():
        times = []
        for _ in range(15):
            begin = time.perf_counter()
            run.advance()
            QApplication.processEvents()
            times.append((time.perf_counter() - begin) * 1000)
        return statistics.median(times)

    lib.pump(run, 50)
    QApplication.processEvents()
    small = median_ms()
    lib.pump(run, 2500 - len(run.rows))
    large = median_ms()
    assert large < 3 * small, f"{small:.1f} ms at 50 rows, {large:.1f} ms at 2500 rows"


@defect(3, "High")
def test_03_statistics_of_a_feed_that_starts_at_zero_fit_in_memory():
    """start_utc_us 0 is the value in the format description of sources/lab.py. Runs with 4 GiB of address space at most."""
    pytest.importorskip("resource")
    code = f"""
import resource, sys, time
sys.path.insert(0, {str(lib.ROOT / "apps/desktop")!r})
from gsmr_analyzer.core.engine import Simulation
from gsmr_analyzer.core.scenarios import SCENARIOS
from gsmr_analyzer.core.stats import stats_of
event = Simulation(SCENARIOS["NORMAL"]).generate(1)[0]
event.t_ms = time.time_ns() // 1_000_000  # what LabFeedSource gives an event of now if the feed starts at 0
resource.setrlimit(resource.RLIMIT_AS, (4 << 30, 4 << 30))
stats_of([event]).rate_series(None, None)  # the call of the statistics panel for a replay
"""
    p = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60)
    assert p.returncode == 0, p.stderr.strip().splitlines()[-1]


@defect(3, "High")
def test_03_an_experiment_with_a_late_event_can_be_opened(main_window, qtbot, make_late):
    """25 days are more than 2**31 ms, the limit of the slider."""
    number = make_late(main_window.storage, 25)
    with qtbot.captureExceptions() as errors:
        main_window.session.open_experiment(number)
        qtbot.waitUntil(lambda: main_window.session.mode == "REPLAY", timeout=20_000)
        qtbot.wait(100)
    assert not errors, f"{len(errors)} unhandled errors, first {errors[0][0].__name__}"


# ---- Medium


@defect(4, "Medium")
@pytest.mark.parametrize("changes,line", [({}, '{"heartbeat": 1' + "0" * 400 + "}\n"), ({"start_utc_us": 10**400}, "")], ids=["heartbeat", "start"])
def test_04_one_very_large_number_does_not_end_the_feed(feed_line, read_feed, changes, line):
    from gsmr_analyzer.sources.base import SourceProblem

    with no_error("the source fails for good"):
        with contextlib.suppress(SourceProblem):  # a refusal with a reason would be correct as well
            read_feed(feed_line.header(**changes) + feed_line.event(1) + line + feed_line.event(2))


@defect(5, "Medium")
@pytest.mark.parametrize("kind", ["csv", "json"])
def test_05_one_impossible_time_stamp_does_not_prevent_the_export(feed_line, read_feed, tmp_path, kind):
    from gsmr_analyzer.core import export

    _, batch = read_feed(feed_line.header() + feed_line.event(1) + feed_line.event(2, (1 << 62) - 1) + feed_line.event(3))
    with no_error(f"no {kind} export at all"):
        getattr(export, f"export_{kind}")(tmp_path / f"out.{kind}", batch.events, lambda e: "")


@defect(5, "Medium")
def test_05_one_wrong_time_stamp_does_not_change_the_time_of_later_events(feed_line, read_feed):
    year = 365 * 86_400 * 10**6
    _, batch = read_feed(feed_line.header() + feed_line.event(1) + feed_line.event(2, feed_line.now + year) + feed_line.event(3, feed_line.now + 1000))
    assert len(batch.events) < 3 or batch.events[2].t_ms < 60_000, f"event 3 is shown at {batch.events[2].t_ms / 86_400_000:.0f} days"


@defect(6, "Medium")
def test_06_a_file_that_is_away_for_a_moment_does_not_end_the_run(run, make, monkeypatch):
    """The same file (same inode) comes back 0 ms later. On Windows a program that opens it exclusively has the same effect."""
    path = make([1, 2, 3], end="END\n")
    lib.attach(run, path, monkeypatch)
    lib.pump(run, 2)
    away = path.with_suffix(".away")
    path.rename(away)
    run.advance()
    away.rename(path)
    lib.pump(run)
    assert samples(run) == [1, 2, 3], f"stopped for good after {samples(run)}"


@defect(7, "Medium")
def test_07_events_in_another_order_are_not_counted_as_lost_twice(feed_line, read_feed):
    _, batch = read_feed(feed_line.header() + "".join(feed_line.event(i) for i in (1, 2, 5, 3, 6)))
    assert batch.missing <= 2, f"{batch.missing} reported missing; only number 4 is"


@defect(7, "Medium")
def test_07_repeated_events_are_noticed(feed_line, read_feed):
    _, batch = read_feed(feed_line.header() + "".join(feed_line.event(i) for i in (1, 2, 3, 2, 3, 4)))
    assert len(batch.events) == 4 or batch.rejected == 2, f"{len(batch.events)} events from 4 numbers, no counter shows it"


@defect(8, "Medium")
def test_08_an_rf_level_says_to_which_tuning_it_belongs(main_window, qtbot):
    """RF window with its built-in SIMULATION source. The level right after a new centre frequency is still the old one."""
    from dataclasses import replace

    from gsmr_rf.api import Source

    rf = main_window.open_lab("rf")
    run = main_window.open_lab("etcs").run
    rf.panel.choose_source(Source.SIMULATION)
    rf.panel.toggle()
    qtbot.waitUntil(lambda: rf.panel.frame is not None, timeout=20_000)
    wanted = replace(rf.session.receiver, center_hz=rf.panel.frame.meta.center_hz + 50e6)
    rf.session.set_receiver(wanted)
    run.advance()
    row, old = run.rows[-1], rf.panel.frame.meta.center_hz != wanted.center_hz
    rf.session.stop()
    assert not (old and "band_dbfs" in row) or any("hz" in k or "sequence" in k for k in row), "a level of the old frequency, and no column that says so"


@defect(9, "Medium")
def test_09_the_export_of_a_failed_run_is_not_marked_as_complete(run, make, tmp_path, monkeypatch, warnings_shown):
    lib.attach(run, make([1, 2], text="damaged\n"), monkeypatch)
    lib.pump(run)
    assert run.status == "error" and warnings_shown
    path = tmp_path / "o.csv"
    choose_output(monkeypatch, path)
    run.save()
    with path.open(encoding="utf-8-sig", newline="") as f:
        final = list(csv.DictReader(f))[-1]
    assert final["last"] != "1" or any(re.search("error|failed|partial", str(v), re.I) for v in final.values()), "the file of a failed run ends with last=1, like that of a finished one"


@defect(10, "Medium")
def test_10_the_tab_key_does_not_stop_the_playback(run, make, qtbot, monkeypatch):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication

    window = run.window()
    window.activateWindow()
    run.rate.setCurrentIndex(3)
    lib.attach(run, make(list(range(5, 200))), monkeypatch)
    qtbot.waitUntil(lambda: len(run.rows) >= 3, timeout=5000)
    run.play.setFocus()
    for _ in range(20):
        qtbot.keyClick(QApplication.focusWidget(), Qt.Key.Key_Tab)
        if QApplication.focusWidget() is run.events:
            break
    assert QApplication.focusWidget() is run.events or pytest.fail("the table was not reached")
    assert run.timer.isActive(), f"paused, and the view went back to sample {run.viewer.combo.currentIndex()}"


@defect(11, "Medium")
def test_11_a_failed_save_leaves_the_older_file(run, make, tmp_path, monkeypatch, warnings_shown):
    """The operating system refuses to write more than 300 bytes, as a full disk would."""
    resource = pytest.importorskip("resource")
    path = tmp_path / "earlier-run.csv"
    path.write_text("the results of yesterday")
    choose_output(monkeypatch, path)
    lib.attach(run, make(range(30), end="END\n"), monkeypatch)
    lib.pump(run)
    before = resource.getrlimit(resource.RLIMIT_FSIZE)
    resource.setrlimit(resource.RLIMIT_FSIZE, (300, before[1]))
    try:
        run.save()
    finally:
        resource.setrlimit(resource.RLIMIT_FSIZE, before)
    assert len(warnings_shown) == 1 or pytest.fail("the limit had no effect")
    assert path.read_text(encoding="utf-8-sig") == "the results of yesterday", "the older file is destroyed"


@defect(12, "Medium")
@pytest.mark.parametrize("part", ["decoder/**", "apps/rf/**", "simulations/rf-dsp/**"])
def test_12_a_change_of_bundled_code_starts_the_package_check(part):
    text = (lib.ROOT / ".github/workflows/desktop-windows.yml").read_text(encoding="utf-8")
    assert part in re.search(r"paths: \[(.*?)\]", text)[1], f"{part} is part of the package but does not start the workflow"


@defect(21, "Medium")
@pytest.mark.parametrize("language", ["en", "he"])
def test_21_the_guide_in_the_package_is_about_this_version(language):
    """build.py copies these files into the ZIP and the installer."""
    from gsmr_analyzer import __version__

    text = (lib.ROOT / f"docs/desktop/installation-{language}.md").read_text(encoding="utf-8")
    named = set(re.findall(r"GSMR-Analyzer-(?:Setup-)?(\d+\.\d+\.\d+)", text))
    assert named == {__version__}, f"the guide names files of {named}, the package is {__version__}"


# ---- Low


@defect(13, "Low")
def test_13_the_tables_have_hebrew_headers(run):
    from gsmr_analyzer.ui.lang import tr

    tr.set("he")
    run.viewer.render()
    heads = [t.headerItem().text(i) for t in (run.events, run.viewer.tree) for i in range(t.columnCount())]
    assert any("\u0590" < c < "\u05ff" for h in heads for c in h), heads


@defect(13, "Low")
def test_13_an_error_is_explained_in_hebrew(run, make, monkeypatch, warnings_shown):
    from gsmr_analyzer.ui.lang import tr

    tr.set("he")
    lib.attach(run, make([1], text="9,9,9\n"), monkeypatch)
    lib.pump(run)
    assert any("\u0590" < c < "\u05ff" for c in warnings_shown[0]), warnings_shown


@defect(14, "Low")
def test_14_a_last_row_without_a_line_end_looks_different_from_waiting(run, make, monkeypatch):
    def shown(text):
        lib.attach(run, make([1], text=text), monkeypatch)
        run.timer.stop()
        for _ in range(100):
            run.advance()
        return run.metrics.text(), run.stats.text(), run.note.text(), run.finished

    assert shown("1,2,half a row") != shown(""), "both show WAITING and nothing else, for any length of time"


@defect(15, "Low")
@pytest.mark.parametrize("line", ["", "1,2"], ids=["blank", "short"])
def test_15_an_error_names_the_row(run, make, monkeypatch, warnings_shown, line):
    lib.attach(run, make([1], text=line + "\n"), monkeypatch)
    lib.pump(run)
    assert not warnings_shown or "zip()" not in warnings_shown[0] and re.search(r"\d", warnings_shown[0]), warnings_shown


@defect(16, "Low")
def test_16_rows_that_were_not_saved_are_not_dropped_without_a_question(run, make, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    asked = []
    for name in ("question", "warning", "exec"):
        monkeypatch.setattr(QMessageBox, name, lambda *a, **k: asked.append(a) or QMessageBox.StandardButton.Cancel)
    for _ in range(5):
        run.advance()
    lib.attach(run, make([1]), monkeypatch)
    assert asked or len(run.rows) == 5, "5 rows are gone"


@defect(17, "Low")
def test_17_rows_after_the_last_mark_are_reported(run, recs, make, monkeypatch, warnings_shown):
    text = f"0,1,{recs[1].fixture_id},1\n1,2,{recs[2].fixture_id},\n"
    lib.attach(run, make(text=text, header=f"{lib.HEADER},last"), monkeypatch)
    lib.pump(run)
    assert len(run.rows) == 2 or warnings_shown or "1" in run.metrics.text().split("RF")[0], "row 2 is ignored and the state is DONE"


@defect(18, "Low")
@pytest.mark.parametrize("text", ["0_1", " +1", "\u0661"], ids=["underscore", "sign", "arabic-digit"])
def test_18_only_plain_numbers_are_accepted(run, recs, make, monkeypatch, text):
    lib.attach(run, make(text=f"0,{text},{recs[1].fixture_id}\n", end="END\n"), monkeypatch)
    lib.pump(run)
    assert not run.rows, f"{text!r} was read as sample 1"


@defect(19, "Low")
def test_19_the_time_column_has_one_format(run, monkeypatch):
    from gsmr_analyzer.ui import fixture_run

    for now in (1_800_000_000.0, 1_800_000_000.25):
        monkeypatch.setattr(fixture_run.time, "time", lambda n=now: n)
        run.advance()
    monkeypatch.undo()
    assert len({len(r["host_utc"]) for r in run.rows}) == 1, [r["host_utc"] for r in run.rows]


@defect(20, "Low")
def test_20_every_installed_runtime_package_has_a_fixed_version():
    from packaging.requirements import Requirement

    lines = (lib.ROOT / "apps/desktop/requirements/runtime.txt").read_text(encoding="utf-8").splitlines()
    fixed = {line.split("==")[0].lower() for line in lines if "==" in line and not line.startswith("#")}
    loose = []
    for name in sorted(fixed):
        for text in metadata.requires(name) or []:
            r = Requirement(text)
            if (not r.marker or r.marker.evaluate({"extra": ""})) and r.name.lower() not in fixed and "==" not in str(r.specifier):
                loose.append(f"{name} -> {r}")
    assert not loose, loose
