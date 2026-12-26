"""Schedule playback in the fixture window: control, state, comparison, export, RF columns, language, lifecycle."""

import csv
import threading
import time
from datetime import UTC, datetime
from types import SimpleNamespace as NS

import pytest
import s17lib as lib


def samples(run):
    return [r["sample"] for r in run.rows]


def saved(run, path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog

    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(lambda *a, **k: (str(path), "")))
    run.save()
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def test_pause_and_resume_lose_and_repeat_nothing(run, make, qtbot, monkeypatch):
    wanted = [(i * 3) % 200 for i in range(24)]
    run.rate.setCurrentIndex(3)
    lib.attach(run, make(wanted, end="END\n"), monkeypatch)
    for stop_at in (4, 9, 15):
        qtbot.waitUntil(lambda n=stop_at: len(run.rows) >= n, timeout=5000)
        run.play.click()
        count = len(run.rows)
        qtbot.wait(250)
        assert len(run.rows) == count, "events arrive while paused"
        run.play.click()
    qtbot.waitUntil(lambda: run.finished, timeout=5000)
    assert samples(run) == wanted and [r["index"] for r in run.rows] == list(range(24))
    assert run.events.topLevelItemCount() == 24 and sum(run.counts.values()) == 24


def test_a_slow_producer_with_half_written_rows(run, make, recs, qtbot, monkeypatch):
    wanted = list(range(10, 22))
    path = make()
    run.rate.setCurrentIndex(3)
    lib.attach(run, path, monkeypatch)

    def produce():
        for i, n in enumerate(wanted):
            line = f"{i},{n},{recs[n].fixture_id}\n"
            for part in (line[:9], line[9:]):
                with path.open("a", newline="") as f:
                    f.write(part)
                time.sleep(0.07)
        with path.open("a", newline="") as f:
            f.write("END\n")

    producer = threading.Thread(target=produce)
    producer.start()
    seen = set()
    qtbot.waitUntil(lambda: seen.add(run.metrics.text().split()[0]) or run.finished, timeout=8000)
    producer.join()
    assert samples(run) == wanted
    assert {"WAITING", "RUNNING"} <= seen and run.metrics.text().startswith("DONE")


def test_reset_and_start_again(run, make, monkeypatch):
    path = make([1, 2, 3, 4], end="END\n")
    lib.attach(run, path, monkeypatch)
    lib.pump(run, 3)
    run.clear.click()
    assert not run.rows and run.source is None and not run.timer.isActive() and run.kind.isEnabled()
    assert not run.quality and not run.counts and run.events.topLevelItemCount() == 0
    lib.attach(run, path, monkeypatch)
    lib.pump(run)
    assert samples(run) == [1, 2, 3, 4] and run.finished


def test_an_error_stops_and_keeps_the_rows(run, make, monkeypatch, tmp_path, warnings_shown):
    lib.attach(run, make([1, 2], text="wrong\n"), monkeypatch)
    lib.pump(run)
    assert run.finished and run.status == "error" and len(warnings_shown) == 1 and not run.timer.isActive()
    assert not run.play.isEnabled() and not run.step.isEnabled() and "ERROR" in run.stats.text()
    assert [int(r["sample"]) for r in saved(run, tmp_path / "o.csv", monkeypatch)] == [1, 2]


def test_verdict_comparison_counts(run, recs, tmp_path, monkeypatch):
    chosen = [0, 1, 2, 3]
    truth = [str(recs[n].decoded().verdict) for n in chosen]
    given = [truth[0], "CHANGED-BY-TEST", "", truth[3]]
    path = tmp_path / "v.csv"
    path.write_text(f"{lib.HEADER},verdict\n" + "".join(f"{i},{n},{recs[n].fixture_id},{v}\n" for i, (n, v) in enumerate(zip(chosen, given))) + "END\n")
    lib.attach(run, path, monkeypatch)
    lib.pump(run)
    assert [r["comparison"] for r in run.rows] == ["MATCH", "CHANGED", "", "MATCH"]
    assert (run.quality["checked"], run.quality["changed"]) == (3, 1) and [r["verdict"] for r in run.rows] == truth


def test_export_and_second_run_agree(run, make, tmp_path, monkeypatch):
    lib.attach(run, make([9, 8, 7, 300, 700], end="END\n"), monkeypatch)
    lib.pump(run)
    path = tmp_path / "תיקייה בעברית" / "הרצה ראשונה.csv"
    path.parent.mkdir()
    first = saved(run, path, monkeypatch)
    lib.attach(run, path, monkeypatch)
    lib.pump(run)
    assert samples(run) == [9, 8, 7, 300, 700] and run.finished and run.metrics.text().startswith("DONE")
    assert run.quality["checked"] == 5 and run.quality["changed"] == 0
    assert [r["fixture"] for r in run.rows] == [r["fixture"] for r in first]


def test_the_input_file_is_not_overwritten(run, make, monkeypatch, warnings_shown):
    path = make([1, 2], end="END\n")
    before = path.read_bytes()
    lib.attach(run, path, monkeypatch)
    lib.pump(run)
    saved(run, path, monkeypatch)
    assert path.read_bytes() == before and warnings_shown == ["Choose a different output file"]


def test_time_columns(run):
    run.kind.setCurrentText("ALL")
    before = datetime.now(UTC)
    for _ in range(50):
        run.advance()
    stamps = [datetime.fromisoformat(r["host_utc"]) for r in run.rows]
    assert before <= stamps[0] and stamps == sorted(stamps) and stamps[-1] <= datetime.now(UTC)
    assert all(s.utcoffset().total_seconds() == 0 for s in stamps)
    assert [r["scheduled_ms"] for r in run.rows] == [i * 1000 for i in range(50)]


def window_with(age=0.1, state="STREAMING", source="SIMULATION", frame_source="SIMULATION", now=1000.0):
    meta = NS(time_utc=now - age, source=frame_source, incomplete=False, clipping=True, overload=False)
    return NS(panel=NS(frame=NS(meta=meta, measurements=NS(total_power_db=-40.0))), session=NS(status=NS(state=state, source=source)))


@pytest.mark.parametrize("age,ok", [(0, True), (1.0, True), (1.001, False), (60, False), (-0.001, False)])
def test_only_a_fresh_rf_value_is_shown(age, ok):
    from gsmr_analyzer.ui.fixture_run import rf_snapshot

    assert bool(rf_snapshot(window_with(age), 1000.0)) is ok


@pytest.mark.parametrize("change", [{"state": s} for s in ("STOPPED", "STARTING", "RECONNECTING", "ERROR")] + [{"source": "LIVE_RF"}])
def test_no_rf_value_of_a_stopped_or_other_source(change):
    from gsmr_analyzer.ui.fixture_run import rf_snapshot

    assert rf_snapshot(window_with(**change), 1000.0) == {} and rf_snapshot(None, 1000.0) == {}


def test_rf_values_end_with_the_measurement(main_window, qtbot):
    """The real RF window with its built-in SIMULATION source. No radio library is loaded."""
    from gsmr_rf.api import Source

    rf = main_window.open_lab("rf")
    run = main_window.open_lab("etcs").run
    run.advance()
    assert "band_dbfs" not in run.rows[-1]
    rf.panel.choose_source(Source.SIMULATION)
    rf.panel.toggle()
    qtbot.waitUntil(lambda: rf.panel.frame is not None, timeout=20_000)
    run.advance()
    assert run.rows[-1]["rf_source"] == "SIMULATION" and 0 <= run.rows[-1]["rf_age_ms"] <= 1000
    rf.session.stop()
    qtbot.waitUntil(lambda: rf.session.status.state == "STOPPED", timeout=5000)
    run.advance()
    assert "band_dbfs" not in run.rows[-1] and run.quality["rf"] == 1
    rf.close()
    qtbot.waitUntil(lambda: "rf" not in main_window.lab_windows)
    run.advance()
    assert "band_dbfs" not in run.rows[-1]


def test_language_change_keeps_the_run(main_window, make, monkeypatch, warnings_shown):
    run = main_window.open_lab("etcs").run
    lib.attach(run, make([1, 2, 3]), monkeypatch)
    lib.pump(run, 3)
    count = len(run.rows)
    main_window.set_language("he")
    assert len(run.rows) == count and run.play.text() == "הרצה" and "שינויים" in run.metrics.text() and "מדידת" in run.note.text()
    main_window.set_language("en")
    lib.pump(run)
    assert samples(run) == [1, 2, 3]


def test_windows_are_released(main_window, qtbot):
    import gc
    import weakref

    from PySide6.QtWidgets import QApplication

    gone = []
    for key in ("etcs", "s2") * 5:
        window = main_window.open_lab(key)
        gone.append(weakref.ref(window))
        window.close()
        del window
        qtbot.waitUntil(lambda k=key: k not in main_window.lab_windows)
    gc.collect()
    assert not [r for r in gone if r() is not None]
    assert not [w for w in QApplication.topLevelWidgets() if type(w).__name__ in ("FixtureWindow", "ResultsLab")]


def test_closing_during_playback_is_clean(main_window, make, monkeypatch, qtbot):
    window = main_window.open_lab("etcs")
    window.run.rate.setCurrentIndex(3)
    lib.attach(window.run, make([1] * 50), monkeypatch)
    assert window.run.timer.isActive()
    window.close()
    qtbot.waitUntil(lambda: "etcs" not in main_window.lab_windows)
    qtbot.wait(300)  # an exception in a late timer tick would fail the test
