from PySide6.QtCore import Qt
from gsmr_analyzer.sources.base import Mode


def test_inspect_fixture(window, qtbot):
    panel = window.open_lab("etcs")
    assert panel.combo.count() > 100
    assert window.open_lab("etcs") is panel
    for i in (0, panel.combo.count() - 1):
        panel.combo.setCurrentIndex(i)
        leaf = next(t for t in panel.items.values() if not t.childCount() and t.data(0, Qt.UserRole)[1] > t.data(0, Qt.UserRole)[0])
        a, b = leaf.data(0, Qt.UserRole)
        panel.tree.setCurrentItem(leaf)
        assert panel.bits.textCursor().selectedText() == panel.bits.toPlainText()[a:b]
        other = next(t for t in panel.items.values() if not t.childCount() and
                     t.data(0, Qt.UserRole)[0] > b and t.data(0, Qt.UserRole)[1] > t.data(0, Qt.UserRole)[0])
        cursor = panel.bits.textCursor()
        cursor.setPosition(other.data(0, Qt.UserRole)[0])
        panel.bits.setTextCursor(cursor)
        assert panel.tree.currentItem() is other
    window.set_language("he")
    assert "בדיקה" in panel.summary.text()
    panel.close()
    qtbot.waitUntil(lambda: "etcs" not in window.lab_windows)


def test_rf_tool_is_separate(window, qtbot):
    before = window.session.mode
    window.select_workspace(Mode.LIVE_RF)
    panel = window.lab_windows["rf"]
    assert panel.isVisible() and window.session.mode == before
    panel.close()
    qtbot.waitUntil(lambda: "rf" not in window.lab_windows)


def test_run(window, qtbot, tmp_path, monkeypatch):
    import csv
    from PySide6.QtWidgets import QFileDialog
    panel = window.open_lab("etcs")
    run = panel.run
    run.rate.setCurrentIndex(3)
    run.play.click()
    qtbot.waitUntil(lambda: len(run.rows) >= 3, timeout=3000)
    run.events.setCurrentItem(run.events.topLevelItem(1))
    assert not run.timer.isActive()
    assert panel.samples[panel.combo.currentIndex()].id == run.rows[1]["fixture"]
    assert "rf_age_ms" not in run.rows[0]
    path = tmp_path / "report.csv"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args: (str(path), ""))
    run.export.click()
    with path.open(encoding="utf-8-sig") as f:
        assert len(list(csv.DictReader(f))) == len(run.rows)
    for kind in ("BALISE", "LOOP", "ALL"):
        run.kind.setCurrentText(kind)
        assert not run.rows
        run.step.click()
        assert run.rows[0]["fixture"] == panel.samples[panel.combo.currentIndex()].id


def test_results(window):
    panel = window.open_lab("s2")
    assert len(panel.charts) == 40 and len(panel.experiments) == 10
    for i in range(40):
        panel.chart.setCurrentIndex(i)
        assert not panel.original.isNull()
    for i in range(10):
        panel.experiment.setCurrentIndex(i)
        assert panel.raw.toPlainText()
    panel.speed.setValue(0)
    assert "0.00 Hz" in panel.estimate.text()


def test_rf_age():
    from types import SimpleNamespace as NS
    from gsmr_analyzer.ui.fixture_run import rf_snapshot
    meta = NS(time_utc=10, source="test", incomplete=False, clipping=False, overload=False)
    frame = NS(meta=meta, measurements=NS(total_power_db=-42))
    status = NS(state="STREAMING", source="test")
    tool = NS(panel=NS(frame=frame), session=NS(status=status))
    assert rf_snapshot(tool, 10.5)["band_dbfs"] == -42
    assert not rf_snapshot(tool, 9) and not rf_snapshot(tool, 12)
    status.source = "other"
    assert not rf_snapshot(tool, 10)


def test_external_schedule(window, tmp_path, monkeypatch, qtbot):
    from PySide6.QtWidgets import QFileDialog
    path = tmp_path / "scenario.csv"
    run = window.open_lab("etcs").run
    r = run.records[1]
    path.write_text(f"index,sample,fixture\n0,1,{r.fixture_id}", encoding="utf8")
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *args: (str(path), ""))
    run.rate.setCurrentIndex(3)
    run.feed.click()
    qtbot.waitUntil(lambda: run.source.header is not None)
    run.advance()
    assert not run.rows
    with path.open("a", encoding="utf8") as f:
        f.write("\nEND\n")
    qtbot.waitUntil(lambda: run.finished)
    assert run.rows[0]["sample"] == 1 and not run.timer.isActive()
    run.clear.click()
    assert run.kind.isEnabled() and not run.source


def test_schedule_rejects_mismatch(tmp_path):
    import pytest
    from gsmr_analyzer.ui.schedule import Schedule
    from types import SimpleNamespace
    path = tmp_path / "bad.csv"
    for row in ("1,0,a", "0,-1,a", "0,0,b", "0,1,a", "0,0,a,b"):
        path.write_text("index,sample,fixture\n" + row + "\n")
        source = Schedule(path, [SimpleNamespace(fixture_id="a")])
        source.poll()
        with pytest.raises(ValueError):
            source.poll()


def test_roundtrip_comparison(window, tmp_path, monkeypatch, qtbot):
    from PySide6.QtWidgets import QMessageBox
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.Discard)
    from PySide6.QtWidgets import QFileDialog
    path = tmp_path / "roundtrip.csv"
    run = window.open_lab("etcs").run
    run.results.click()
    assert window.lab_windows["s2"].isVisible()
    run.rf.click()
    assert window.lab_windows["rf"].isVisible()
    run.step.click()
    first = run.rows[0]["verdict"]
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args: (str(path), ""))
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *args: (str(path), ""))
    run.save()
    run.rate.setCurrentIndex(3)
    for expected in ("MATCH", "CHANGED"):
        run.feed.click()
        qtbot.waitUntil(lambda: run.finished)
        assert run.rows[0]["comparison"] == expected
        assert run.rows[0]["verdict"] == first
        assert run.quality["checked"] == 1
        assert run.quality["changed"] == int(expected == "CHANGED")
        path.write_text(path.read_text(encoding="utf-8-sig").replace(first, "OTHER"))
    window.set_language("he")
    assert "שינויים" in run.metrics.text()


def test_timed_replay(window, tmp_path, qtbot, monkeypatch):
    from PySide6.QtWidgets import QFileDialog
    from gsmr_analyzer.ui.schedule import RecordedRun
    import pytest
    run = window.open_lab("etcs").run
    path = tmp_path / "timed.csv"
    data = "index,sample,fixture,host_utc,last\n" + "".join(
        f"{i},{i},{run.records[i].fixture_id},2026-01-01T00:00:00.{ms:03d}+00:00,{int(i==2)}\n"
        for i, ms in enumerate([0, 500, 625]))
    path.write_text(data)
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a: (str(path), ""))
    run.recorded.click()
    qtbot.waitUntil(lambda: len(run.rows) == 1)
    run.play.click()
    qtbot.wait(550)
    assert len(run.rows) == 1 and not run.rate.isEnabled()
    run.play.click()
    qtbot.waitUntil(lambda: run.finished, timeout=3000)
    assert [x["scheduled_ms"] for x in run.rows] == [0, 500, 625]
    run.clear.click()
    assert run.rate.isEnabled() and run.timer.interval() == run.rate.currentData()
    for invalid in (data.replace(".625", ".100"), data[:-2], data + "extra\n"):
        path.write_text(invalid)
        with pytest.raises(ValueError):
            RecordedRun(path, run.records)


def test_replay_relocates_and_compares_fields(window, tmp_path, monkeypatch, qtbot):
    from PySide6.QtWidgets import QFileDialog
    from gsmr_analyzer.ui.schedule import content_id
    run = window.open_lab("etcs").run
    r = run.records[0]
    path = tmp_path / "moved.csv"
    path.write_text("index,sample,fixture,content_id,verdict,field_digest,last\n"
                    f"0,99,{r.fixture_id},{content_id(r)},{r.decoded().verdict},{'0'*64},1\n")
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *args: (str(path), ""))
    run.rate.setCurrentIndex(3)
    run.feed.click()
    qtbot.waitUntil(lambda: run.finished)
    assert run.rows[0]["sample"] == 0
    assert run.rows[0]["comparison"] == "CHANGED"


def test_reset_clears_selection_without_seeking(window, qtbot):
    run = window.open_lab("etcs").run
    run.advance()
    run.advance()
    with qtbot.assertNotEmitted(run.events.currentItemChanged):
        run.reset()
    assert run.events.updatesEnabled() and not run.events.signalsBlocked()
    run.advance()
    assert run.events.currentItem() is run.events.topLevelItem(0)


def test_engine_lab(window):
    lab = window.open_lab("engines")
    assert set(lab.examples) == {"ETCS · RADIO", "ETCS · BALISE", "ETCS · LOOP"}
    assert "ACCEPTED" in lab.summary.text()
    assert "03321234501" in [lab.tree.topLevelItem(i).text(1) for i in range(lab.tree.topLevelItemCount())]
    lab.choice.setCurrentIndex(1)
    assert lab.tree.topLevelItemCount() == 77 and lab.tree.topLevelItem(0).text(2) == "MATCH"
    for i in range(2, lab.choice.count()):
        lab.choice.setCurrentIndex(i)
        assert lab.tree.topLevelItemCount() > 1
    window.set_language("he")
    assert "מעבדה" in lab.note.text()
