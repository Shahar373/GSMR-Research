"""The four operating modes in the window."""

import csv

import numpy as np
import pytest

from gsmr_analyzer.core.radio import BINS
from gsmr_analyzer.sources.base import Link, Mode, SourceLost
from gsmr_analyzer.sources.lab import LabFeedWriter
from gsmr_analyzer.sources.rf import LiveRfSource
from gsmr_analyzer.ui.event_table import COLUMNS, wait_for_filter
from gsmr_analyzer.ui.lang import tr
from test_desktop_sources import FakeDevice


@pytest.fixture
def writer(window):
    made = []

    def make(session="S1"):
        made.append(LabFeedWriter(window.session.feed_path, "bench", "own fixtures", session))
        return made[-1]

    yield make
    for w in made:
        w.close()


def column(window, name, row=0):
    return window.events.model.index(row, COLUMNS.index(name)).data()


def test_all_modes_can_be_chosen_and_are_named(window, qtbot):
    assert [window.modes.itemData(i) for i in range(4)] == ["LIVE_RF", "LAB_LIVE", "REPLAY", "SIMULATION"]
    assert "SIMULATED" in window.badge.text() and window.scenario_item.isVisible()
    window.set_mode(Mode.LAB_LIVE)
    assert "LAB_GENERATED" in window.badge.text() and not window.scenario_item.isVisible() and window.modes.currentData() == "LAB_LIVE"
    window.set_mode(Mode.REPLAY)  # needs an experiment, so the history opens and the mode stays
    assert window.history.isVisible() and window.modes.currentData() == "LAB_LIVE"
    window.choose("WEAK_SIGNAL")
    assert window.session.mode == Mode.SIMULATION and window.modes.currentData() == "SIMULATION"


def test_live_rf_without_a_driver_shows_nothing_else(window, qtbot):
    window.session.set_speed(10.0)
    window.start()
    qtbot.waitUntil(lambda: len(window.session.events) > 30 and bool(window.waterfall.times), timeout=15_000)
    window.set_mode(Mode.LIVE_RF)
    window.start()
    qtbot.waitUntil(lambda: window.session.status.link == Link.UNAVAILABLE, timeout=5000)
    qtbot.wait(300)
    s = window.session
    assert s.events == [] and window.events.model.rows == [] and s.t_ms == 0 and s.state == "STOPPED"
    assert window.spectrum.last is None and window.waterfall.times == [] and window.waterfall.data.max() < -200
    assert tr("link.reason.RF_NO_DRIVER") in window.notice.text.text() and window.notice.isVisible()
    assert "SIMULATED" not in window.badge.text() + window.spectrum.mark.text() and window.badge.text() == tr("badge.none")
    assert not window.actions_["record"].isEnabled() and not window.actions_["save"].isEnabled()
    for code in ("he", "en"):
        window.set_language(code)
        assert tr("link.reason.RF_NO_DRIVER") in window.notice.text.text()


def test_lab_feed_recorded_and_replayed(window, qtbot, writer, make_events, tmp_path):
    raw = [e.raw for e in make_events(60, "NORMAL")]
    s = window.session
    window.set_mode(Mode.LAB_LIVE)
    window.record()
    qtbot.waitUntil(lambda: s.status.reason == "LAB_MISSING", timeout=5000)
    assert not window.actions_["pause"].isEnabled()
    w = writer()
    for r in raw:
        w.send(r)
    qtbot.waitUntil(lambda: len(s.events) == 60, timeout=10_000)
    wait_for_filter(window.events)
    assert column(window, "origin") == "LAB_GENERATED" and column(window, "id").startswith("LAB-")
    assert window.spectrum.last is None and window.spectrum.mark.text() == tr("plot.no_spectrum")
    w.end()
    qtbot.waitUntil(lambda: s.state == "STOPPED", timeout=5000)  # the end of the feed ends the recording as well
    assert s.recording is None and s.status.link == Link.ENDED
    qtbot.waitUntil(lambda: not window.storage.pending, timeout=5000)
    s.open_experiment(1)
    qtbot.waitUntil(lambda: s.mode == Mode.REPLAY, timeout=5000)
    wait_for_filter(window.events)
    assert [e.raw for e in s.events] == raw and column(window, "origin") == "REPLAYED"
    s.select(s.events[5])
    words = window.inspector.simple.toPlainText()
    assert "REPLAYED" in words and "LAB_GENERATED" in words and "lab-feed" in words
    window.docks["scenario"].raise_()
    assert "bench" in window.docks["scenario"].widget().values["source"].text()
    window.events.search.setText("replayed")
    window.events._filter()
    wait_for_filter(window.events)
    assert len(window.events.model.rows) == 60
    window.export("csv", str(tmp_path / "out.csv"))
    qtbot.waitUntil(lambda: not window.storage.pending, timeout=5000)
    rows = list(csv.DictReader((tmp_path / "out.csv").open(encoding="utf-8-sig")))
    assert {(r["provenance"], r["origin"], r["source"]) for r in rows} == {("REPLAYED", "LAB_GENERATED", "lab-feed")}
    s.leave_replay()
    assert s.mode == Mode.LAB_LIVE


def test_lost_connection_is_shown_and_heals(window, qtbot):
    device, s = FakeDevice(), window.session
    s.factories[Mode.LIVE_RF] = lambda: LiveRfSource(device)
    window.set_mode(Mode.LIVE_RF)
    window.start()
    qtbot.waitUntil(lambda: bool(window.waterfall.times), timeout=5000)
    assert "MEASURED" in window.badge.text() and "MEASURED" in window.spectrum.mark.text()
    assert window.spectrum.unit == "dBFS" and window.waterfall.data.shape[1] == 256 and window.spectrum.figures.isVisible()
    device.lost = True
    qtbot.waitUntil(lambda: s.status.link == Link.RECONNECTING, timeout=5000)
    qtbot.wait(200)
    n = len(window.waterfall.times)
    qtbot.wait(200)
    assert len(window.waterfall.times) == n and s.events == [] and s.state == "RUNNING"
    window.notice.update_state()
    assert tr("notice.nothing") in window.notice.text.text() and window.badge.text() == tr("badge.none")
    device.lost = False
    qtbot.waitUntil(lambda: s.status.link == Link.CONNECTED and len(window.waterfall.times) > n, timeout=10_000)
    window.set_mode(Mode.SIMULATION)
    window.start()
    qtbot.waitUntil(lambda: bool(window.waterfall.times), timeout=5000)
    assert window.waterfall.data.shape[1] == BINS and window.spectrum.unit == "dB (sim)" and "SIMULATED" in window.spectrum.mark.text()


def test_measurements_cannot_be_stored(window, qtbot):
    window.session.factories[Mode.LIVE_RF] = lambda: LiveRfSource(FakeDevice())
    window.set_mode(Mode.LIVE_RF)
    window.start()
    qtbot.waitUntil(lambda: bool(window.waterfall.times), timeout=5000)
    window.session.start_recording("x")
    window.session.save("x")
    assert window.session.recording is None and not window.storage.pending


def test_display_rates_do_not_change_the_data(window, qtbot):
    s, frames, batches = window.session, [], []
    s.frame.connect(frames.append)
    s.added.connect(batches.append)
    window.apply_config({**window.config, "refresh_events": 10, "refresh_pictures": 5})
    s.set_speed(10.0)
    window.start()
    qtbot.wait(1500)
    s.stop()
    assert len(batches) <= 18 and s.status.counters.dropped == 0 and s.status.counters.received == len(s.events) > 50
    assert [e.no for e in s.events] == list(range(1, len(s.events) + 1))
    assert len(frames) >= 20 and np.all(np.diff([f.t_ms for f in frames]) >= 0)  # pictures arrive in groups, in order


def test_a_source_error_reaches_the_user(window, qtbot):
    class Broken(LiveRfSource):
        def open(self):
            raise SourceLost("IO", "cable <b>")

    window.session.factories[Mode.LIVE_RF] = Broken
    window.set_mode(Mode.LIVE_RF)
    window.start()
    qtbot.waitUntil(lambda: window.session.status.attempts >= 1, timeout=5000)
    qtbot.wait(50)
    assert "cable <b>" in window.notice.text.text() and window.session.state == "RUNNING"
    window.session.stop()
    assert window.session.status.link == Link.IDLE and not window.session.runner.alive
