"""The application as a user sees it: start, layout, languages, table, inspector, recording, replay, shutdown."""

import json
import subprocess
import sys
from pathlib import Path

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QApplication

from gsmr_analyzer import __version__
from gsmr_analyzer.core.engine import Simulation
from gsmr_analyzer.core.scenarios import SCENARIOS
from gsmr_analyzer.storage.store import Store
from gsmr_analyzer.ui.event_table import COLUMNS, wait_for_filter
from gsmr_analyzer.ui.history import CompareWindow
from gsmr_analyzer.ui.lang import tr

APP = Path(__file__).resolve().parents[1]


# ---- start, window, shutdown
def test_version_option():
    out = subprocess.run([sys.executable, "-m", "gsmr_analyzer", "--version"], cwd=APP, capture_output=True, text=True, timeout=60)
    assert out.returncode == 0 and __version__ in out.stdout


def test_main_window_has_all_parts(window):
    assert set(window.docks) == {"spectrum", "waterfall", "channels", "scenario", "controls", "inspector", "hex", "binary", "ascii",
                                 "timeline", "statistics"}  # fmt: skip
    assert __version__ in window.windowTitle()
    assert window.badge.isVisible() and "SYNTHETIC" in window.badge.text().upper()
    assert window.minimumSizeHint().width() <= 910  # fits 1366 pixels at 150 %


def test_live_simulation_runs_pauses_and_stops(window, qtbot):
    window.session.set_speed(10.0)
    window.start()
    qtbot.waitUntil(lambda: len(window.session.events) > 60 and bool(window.waterfall.times), timeout=15_000)
    window.session.pause()
    n = len(window.session.events)
    qtbot.wait(150)
    assert len(window.session.events) == n
    window.start()
    qtbot.waitUntil(lambda: len(window.session.events) > n + 10, timeout=15_000)
    window.session.stop()
    live = window.session.events
    again = Simulation(SCENARIOS["NORMAL"]).generate(len(live))
    assert [e.raw for e in live] == [e.raw for e in again]  # no event was lost between the threads


def test_clean_shutdown_while_recording(make_window, qtbot, tmp_path):
    window = make_window()
    window.session.set_speed(10.0)
    window.record()
    qtbot.waitUntil(lambda: len(window.session.events) > 50, timeout=15_000)
    window.close()
    assert not window.session.runner.alive
    shown = len(window.session.events)
    store = Store(tmp_path / "history.sqlite3")
    rows = store.experiments()
    assert store.recovered == 0 and rows[0]["state"] == "COMPLETE" and rows[0]["event_count"] == shown
    store.close()


# ---- layouts
def test_layout_is_saved_and_restored(make_window, tmp_path):
    first = make_window()
    first.docks["channels"].hide()
    first.docks["waterfall"].setFloating(True)
    QApplication.processEvents()
    first.close()
    second = make_window()
    assert second.docks["channels"].isHidden() and second.docks["waterfall"].isFloating()
    second.default_layout()
    assert not second.docks["channels"].isHidden() and not second.docks["waterfall"].isFloating()


def test_named_layouts_and_bad_layout_data(window):
    window.docks["hex"].hide()
    window.save_layout("עבודה & test")
    window.default_layout()
    assert not window.docks["hex"].isHidden()
    assert window.restore_layout(window.settings.get("layouts")["עבודה & test"])
    assert window.docks["hex"].isHidden()
    assert not window.restore_layout("AAAA")
    assert not window.docks["hex"].isHidden()  # the default is used instead


def test_default_layout_shows_one_tab_bar_per_group(window):
    for _ in range(3):
        window.default_layout()
        QApplication.processEvents()
        assert len([b for b in window._tab_bars() if b.isVisible()]) == 3


# ---- languages
def test_language_switch_without_restart(window, make_events, fill):
    fill(window, make_events(40, "NORMAL"))
    assert not window.isRightToLeft() and window.actions_["stop"].text() == "Stop"
    window.next_language()
    assert tr.code == "he" and window.isRightToLeft() and window.events.view.isRightToLeft()
    assert window.actions_["stop"].text() == tr("action.stop") != "Stop"
    assert window.docks["inspector"].windowTitle() == tr("dock.inspector")
    assert window.docks["inspector"].widget().isRightToLeft() and window.menuBar().isRightToLeft()
    window.next_language()
    assert not window.isRightToLeft() and window.actions_["stop"].text() == "Stop"
    assert window.settings.get("config")["language"] == "en"


def test_hebrew_rows_keep_technical_values_left_to_right(window, make_events, fill):
    fill(window, make_events(200, "MIXED_UL_DL"))
    window.set_language("he")
    wait_for_filter(window.events)
    model = window.events.model
    for row in range(0, 200, 7):
        for name in ("time", "origin", "id", "message", "endpoint"):
            text = model.index(row, COLUMNS.index(name)).data()
            assert text[0] == "\u2066" and text[-1] == "\u2069"
        text = model.index(row, COLUMNS.index("description")).data()
        assert any("א" <= c <= "ת" for c in text)
    window.session.select(window.session.events[5])
    assert "dir='rtl'" in window.inspector._page("")
    assert not window.docks["hex"].widget().isRightToLeft()
    image = window.grab().toImage()  # painting every panel in Hebrew must work
    assert image.width() >= 1600


def test_mixed_language_search(window, make_events, fill):
    events = make_events(300, "NORMAL")
    fill(window, events)
    window.set_language("he")
    window.session.set_mark(events[10].no, True, "לבדוק את SIM-CELL-A שוב")
    window.events.search.setText("SIM-CELL-A שוב")
    window.events._filter()
    wait_for_filter(window.events)
    assert window.events.model.rows == [events[10]]
    window.events.search.setText(tr("status.LOST"))
    window.events._filter()
    wait_for_filter(window.events)
    assert all(e.status == "LOST" for e in window.events.model.rows)


# ---- table
def test_filters(window, make_events, fill):
    events = make_events(3000, "VALIDATION_ERRORS")
    fill(window, events)
    panel = window.events
    assert panel.model.rows == events

    def rows():
        panel._filter()
        wait_for_filter(panel)
        return panel.model.rows

    panel.combos["direction"].setCurrentIndex(panel.combos["direction"].findData("UL"))
    assert rows() == [e for e in events if e.direction == "UL"]
    panel.combos["status"].setCurrentIndex(panel.combos["status"].findData("ERROR"))
    assert rows() == [e for e in events if e.direction == "UL" and e.status == "ERROR"] != []
    panel.combos["direction"].setCurrentIndex(0)
    panel.combos["status"].setCurrentIndex(0)
    panel.search.setText("sim-train-02")
    found = rows()
    assert 0 < len(found) < 3000 and all("SIM-TRAIN-02" in json.dumps(e.args) + e.endpoint for e in found)
    panel.search.clear()
    panel.buttons["filter"].setChecked(True)
    panel.column_filters.edits[COLUMNS.index("message")].setText("beacon")
    assert {e.msg for e in rows()} == {"CELL_BEACON"}
    panel.buttons["filter"].setChecked(False)
    assert rows() == events
    window.session.set_mark(events[7].no, True, "")
    panel.buttons["bookmark"].setChecked(True)
    assert rows() == [events[7]]


def test_new_events_obey_the_filter_and_freeze(window, make_events, fill):
    events, panel = make_events(900, "NORMAL"), window.events
    fill(window, events[:300])
    panel.combos["direction"].setCurrentIndex(panel.combos["direction"].findData("DL"))
    fill(window, events[300:600])
    assert panel.model.rows == [e for e in events[:600] if e.direction == "DL"]
    panel.buttons["freeze"].setChecked(True)
    fill(window, events[600:])
    assert panel.model.waiting == 300 and panel.model.rows[-1].no <= 600
    panel.buttons["freeze"].setChecked(False)
    wait_for_filter(panel)
    assert panel.model.rows == [e for e in events if e.direction == "DL"]
    panel._clear()
    wait_for_filter(panel)
    assert panel.model.rows == [] and len(window.session.events) == 900
    panel.model.restore()
    wait_for_filter(panel)
    assert panel.model.rows


def test_events_that_arrive_during_a_filter_run_are_not_lost(window, make_events):
    events = make_events(40_000)
    window.session._take(events[:30_000])
    window.events.search.setText("SIM")
    window.events._filter()
    assert window.events.model.busy
    window.session._take(events[30_000:])
    wait_for_filter(window.events)
    assert window.events.model.rows == events


def test_sorting_keeps_the_selection(window, make_events, fill):
    events = make_events(500, "NORMAL")
    fill(window, events)
    panel = window.events
    panel.view.setCurrentIndex(panel.model.index(123, 1))
    assert window.session.current is events[123]
    column = COLUMNS.index("endpoint")
    panel.view.sortByColumn(column, Qt.SortOrder.DescendingOrder)
    shown = [e.endpoint for e in panel.model.rows]
    assert shown == sorted(shown, reverse=True)
    assert panel.selected_events() == [events[123]] and window.session.current is events[123]
    panel.view.sortByColumn(1, Qt.SortOrder.AscendingOrder)
    assert panel.model.rows == events


def test_buffer_limit(window, make_events):
    events = make_events(5000)
    window.session.limit = 1000
    window.session._take(events[:900])
    chosen = events[20]
    window.events.view.setCurrentIndex(window.events.model.index(20, 1))
    for i in range(900, 5000, 100):
        window.session._take(events[i : i + 100])
    s = window.session
    assert len(s.events) <= 1100 and s.events[-1] is events[-1] and s.dropped == 5000 - len(s.events)
    assert window.events.model.rows == s.events
    assert s.stats.total == 5000  # totals count everything
    assert s.current is chosen and window.events.selected_events() == []  # the inspector does not jump to another event


def test_copy(window, make_events, fill):
    events = make_events(30, "NORMAL")
    fill(window, events)
    window.events.select_rows(2, 4)
    window.events.copy()
    lines = QApplication.clipboard().text().splitlines()
    assert len(lines) == 4 and all(e.uid in line for e, line in zip(events[2:5], lines[1:]))


# ---- inspector and bytes
def test_selection_is_the_same_in_all_byte_views(window, make_events, fill, qtbot):
    events = make_events(100, "NORMAL")
    fill(window, events)
    event = next(e for e in events if e.msg == "ROLE_REGISTER")
    window.show_event(event.no)
    selection = window.selection
    role = next(f for f in selection.decoded.walk() if f.key == "role")
    window.inspector.set_mode("expert")

    tree = window.inspector.expert_fields
    tree.setCurrentItem(tree._items[id(role)])  # tree to bytes
    assert selection.field is role and selection.range == (role.offset, role.end)
    assert event.raw[slice(*selection.range)].endswith(event.args["role"].encode())

    view = window.docks["hex"].widget()
    view.resize(600, 300)
    code = next(f for f in selection.decoded.walk() if f.key == "code")
    qtbot.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, pos=view.cell_center(code.offset))  # bytes to tree
    assert selection.field is code
    assert tree.selectedItems() == [tree._items[id(code)]]
    assert window.inspector.fields.selectedItems() == [window.inspector.fields._items[id(code)]]
    selection.set_bytes(0, 17)
    assert selection.field.key == "header"
    assert view.byte_at(QPoint(-50, -50)) is None


def test_inspector_shows_related_events_and_sources(window, make_events, fill):
    events = make_events(400, "NORMAL")
    fill(window, events)
    event = next(e for e in events if e.msg == "ACCESS_GRANT")
    window.show_event(event.no)
    text = window.inspector.simple.toPlainText()
    related = window.session.related(event)
    assert related and all(r.txn == event.txn and r.uid in text for r in related)
    window.show_event(related[0].no)
    assert window.session.current is related[0]
    assert tr("evidence.fiction.body") in window.inspector.references.toPlainText()


def test_inspector_accepts_damaged_frames_and_markup(window, make_events, fill):
    events = make_events(1500, "VALIDATION_ERRORS")
    fill(window, events)
    bad = [e for e in events if e.decoded().issues]
    assert len(bad) > 100
    for mode in ("simple", "advanced", "expert"):
        window.inspector.set_mode(mode)
        for e in bad[:25]:
            window.session.select(e)
            assert e.decoded().issues[0].code in window.inspector.issues.toPlainText()
    window.session.set_mark(bad[24].no, False, "<b>x</b><img src=y>")
    assert "<b>x</b><img src=y>" in window.inspector.simple.toPlainText()


# ---- recording, replay, comparison, export
def idle(window, qtbot):
    qtbot.waitUntil(lambda: not window.storage.pending, timeout=30_000)


def store_events(window, qtbot, name="Saved"):
    window.session.save(name)
    idle(window, qtbot)


def open_latest(window, qtbot):
    window.show_history()
    idle(window, qtbot)
    window.history.table.selectRow(0)
    window.history.open()
    qtbot.waitUntil(lambda: window.session.mode == "REPLAY", timeout=30_000)
    wait_for_filter(window.events)


def test_replay_is_deterministic(window, make_events, fill, qtbot):
    import numpy as np

    events = make_events(2000, "MIXED_UL_DL")
    window.choose("MIXED_UL_DL")
    fill(window, events)
    store_events(window, qtbot)
    open_latest(window, qtbot)
    s, frames, visited = window.session, [], []
    assert s.events == events and s.events is not events
    s.frame.connect(lambda f: frames.append(f.power_db))
    s.selected.connect(lambda e: visited.append(e and e.no))

    def play():
        frames.clear()
        visited.clear()
        for t in range(0, 20_000, 250):
            s.seek(t)
        return [f.copy() for f in frames], list(visited), dict(s.channel_counts)

    s.seek(0)
    a = play()
    s.seek(0)
    b = play()
    assert a[1] == b[1] and a[2] == b[2] and all(np.array_equal(x, y) for x, y in zip(a[0], b[0], strict=True))
    n = sum(e.t_ms <= 19_750 for e in events)
    assert s.position == n


def test_replay_controls(window, make_events, fill, qtbot):
    events = make_events(600, "NORMAL")
    fill(window, events)
    store_events(window, qtbot)
    open_latest(window, qtbot)
    s, bar = window.session, window.timeline.bar
    assert bar.isVisibleTo(window.timeline) and s.t_ms == events[0].t_ms
    for _ in range(5):
        window.actions_["next"].trigger()
    assert s.current.no == 6
    window.actions_["previous"].trigger()
    assert s.current.no == 5
    bar.time.setText("00:00:20.000")
    bar._jump()
    assert s.t_ms == 20_000 and s.current.t_ms <= 20_000 < s.events[s.position].t_ms
    bar.time.setText("nonsense")
    bar._jump()
    assert s.t_ms == 20_000
    s.set_speed(10.0)
    window.start()
    qtbot.waitUntil(lambda: s.t_ms > 23_000, timeout=10_000)
    s.pause()
    t = s.t_ms
    qtbot.wait(120)
    assert s.t_ms == t
    s.seek(10**9)
    assert s.t_ms == events[-1].t_ms and s.current is s.events[-1]
    s.leave_replay()
    assert s.mode == "SIMULATION" and s.events == []


def test_marks_made_in_a_replay_are_stored(window, make_events, fill, qtbot):
    fill(window, make_events(50, "NORMAL"))
    store_events(window, qtbot)
    open_latest(window, qtbot)
    window.session.set_mark(12, True, "חשוב: SIM-TRAIN-01")
    open_latest(window, qtbot)
    qtbot.waitUntil(lambda: window.session.marks == {12: (True, "חשוב: SIM-TRAIN-01")}, timeout=5000)


def test_comparison_window(window, make_events, fill, qtbot):
    fill(window, make_events(300, "NORMAL"))
    store_events(window, qtbot, "A")
    store_events(window, qtbot, "B")
    window.show_history()
    idle(window, qtbot)
    rows = window.history.rows
    view = CompareWindow(window.history, window.storage, rows, [r["id"] for r in rows[:2]])
    qtbot.waitUntil(lambda: view.result is not None, timeout=10_000)
    assert view.result.identical and view.verdict.text() == tr("compare.identical") and view.table.rowCount() > 10
    view.close()


def test_export_writes_the_filtered_rows(window, make_events, fill, qtbot, tmp_path):
    fill(window, make_events(400, "NORMAL"))
    panel = window.events
    panel.combos["direction"].setCurrentIndex(panel.combos["direction"].findData("DL"))
    wait_for_filter(panel)
    path = tmp_path / "export.json"
    window.export("json", str(path))
    idle(window, qtbot)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["event_count"] == len(panel.model.rows) > 0 and data["experiment"]["filtered"] is True
    assert {e["direction"] for e in data["events"]} == {"DL"}


def test_export_failure_is_reported(window, make_events, fill, qtbot, tmp_path, monkeypatch):
    fill(window, make_events(5))
    texts = []
    monkeypatch.setattr(window, "warn", texts.append)
    window.export("csv", str(tmp_path / "missing/folder/x.csv"))
    idle(window, qtbot)
    assert len(texts) == 1


def test_damaged_history_does_not_stop_the_application(make_window, tmp_path, monkeypatch):
    from gsmr_analyzer.ui.main_window import MainWindow

    texts = []
    monkeypatch.setattr(MainWindow, "warn", lambda self, text: texts.append(text))
    (tmp_path / "history.sqlite3").write_bytes(b"not a database" * 1000)
    window = make_window()
    assert window.history_ready and len(texts) == 1 and "damaged" in texts[0]


# ---- size
def test_100_000_events_in_the_window(window, make_events, fill, qtbot):
    events = make_events(100_000)
    fill(window, events)
    panel = window.events
    assert len(panel.model.rows) == 100_000
    panel.search.setText("SIM-TRAIN-09")
    panel._filter()
    wait_for_filter(panel)
    assert 0 < len(panel.model.rows) < 100_000
    panel.search.clear()
    panel._filter()
    wait_for_filter(panel)
    store_events(window, qtbot)
    open_latest(window, qtbot)
    assert len(window.session.events) == 100_000 and window.session.events[-1] == events[-1]


@pytest.mark.parametrize("size", [(1366, 728), (1920, 1040), (2560, 1400)], ids=lambda s: f"{s[0]}x{s[1]}")
def test_window_sizes(window, size):
    window.resize(*size)
    window.default_layout()
    QApplication.processEvents()
    assert (window.width(), window.height()) == size
    table = window.events.view
    assert table.width() > size[0] * 0.35 and table.height() > 90
    for name in ("spectrum", "inspector", "timeline"):
        assert window.docks[name].width() > 180 and window.docks[name].height() > 90
