import json
from dataclasses import replace
from types import SimpleNamespace

import pytest

pytest.importorskip("pytestqt")
from PySide6.QtWidgets import QFileDialog
from gsmr_rf.api import Performance, Source, State
from gsmr_rf.ui.app import MainWindow
from gsmr_rf.ui.session import RfSession
from gsmr_rf.ui.stability import Stability, start_check


@pytest.fixture
def live_sim(qtbot):
    session = RfSession(isolated=False)
    window = MainWindow(session)
    qtbot.addWidget(window)
    window.show()
    session.set_source(Source.SIMULATION)
    session.start()
    qtbot.waitUntil(lambda: session.status.state == State.STREAMING, timeout=6000)
    start_check(window)
    yield window.findChild(Stability)
    session.close()


def test_sim_report(live_sim, qtbot, tmp_path, monkeypatch):
    check = live_sim
    check.seconds = 2
    qtbot.waitUntil(lambda: check.done, timeout=6500)
    assert check.data["outcome"] in ("NO_FLAGS", "WARNINGS")
    assert check.data["duration_s"] >= 2
    path = tmp_path / "result.json"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a: (str(path), ""))
    check.export()
    original = json.loads(path.read_text())
    assert original["source"] == "SIMULATION" and "serial" not in original
    check.status(replace(check.initial, state=State.STOPPED))
    assert check.data == original


def test_loss_delta(live_sim):
    check = live_sim
    check.seconds = 1
    check.first = check.last = None
    check.update_metrics(Performance(running_s=1, lost_before_host=12))
    check.frame(SimpleNamespace(meta=SimpleNamespace(source=Source.SIMULATION, clipping=True, incomplete=False, overload=False)))
    check.update_metrics(Performance(running_s=2, samples_received=100, frames=1, lost_before_host=14))
    assert check.data["outcome"] == "WARNINGS"
    assert check.data["lost_before_host"] == 2 and check.data["clipping"] == 1


def test_retune(live_sim):
    check = live_sim
    check.status(replace(check.initial, receiver=replace(check.initial.receiver, center_hz=100e6+12345)))
    assert check.data["outcome"] == "INTERRUPTED"


def test_stall(live_sim):
    live_sim.seen -= 4
    live_sim.watchdog()
    assert live_sim.data["outcome"] == "INTERRUPTED"


def test_driver_standin(mock, qtbot):
    session = RfSession(library=mock.path, isolated=False)
    window = MainWindow(session)
    qtbot.addWidget(window)
    window.show()
    try:
        session.set_source(Source.LIVE_RF)
        session.start()
        qtbot.waitUntil(lambda: session.status.state == State.STREAMING, timeout=6000)
        start_check(window)
        check = window.findChild(Stability)
        check.seconds = 1
        qtbot.waitUntil(lambda: check.done, timeout=6000)
        assert check.data["samples_received"] > 0 and check.data["observed_frames"] > 0
        assert check.data["source"] == "LIVE RF"
    finally:
        session.close()
