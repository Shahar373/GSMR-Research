"""The window: labels, controls, no substitute data, and what a stalled window means for the measurement."""

import json
import time

import pytest

pytest.importorskip("pytestqt")
from PySide6.QtWidgets import QApplication  # noqa: E402

from gsmr_rf.api import Notification, ReceiverConfig, Severity, Source, State  # noqa: E402
from gsmr_rf.ui import theme  # noqa: E402
from gsmr_rf.ui.app import MainWindow, main  # noqa: E402
from gsmr_rf.ui.lang import TEXTS, tr  # noqa: E402
from gsmr_rf.ui.session import RfSession  # noqa: E402
from gsmr_rf.ui.widget import RfMeasurementWidget  # noqa: E402


@pytest.fixture
def panel(request, qtbot, tmp_path):
    """A panel whose engine runs in this process, with the stand-in if the test asks for ``mock``."""
    theme.apply(QApplication.instance())
    tr.set("en")
    library = request.getfixturevalue("mock").path if "mock" in request.fixturenames else str(tmp_path / "none.dll")
    session = RfSession(library=library, isolated=False)
    widget = RfMeasurementWidget(session)
    qtbot.addWidget(widget)
    widget.resize(1400, 850)
    widget.show()
    yield widget
    assert session.close()
    tr.set("en")


def begin(qtbot, panel, source=None):
    if source:
        panel.choose_source(source)
    panel.go.click()
    qtbot.waitUntil(lambda: panel.frame is not None and panel.session.status.state is State.STREAMING, timeout=10_000)
    panel._update_label()


def test_begins_stopped_on_live_rf(panel, qtbot):
    qtbot.wait(150)
    assert panel.source.currentData() == Source.LIVE_RF and panel.session.client._worker is None
    assert "no current data" in panel.badge.text() and panel.frame is None


def test_missing_runtime_is_explained_and_nothing_is_shown(panel, qtbot):
    panel.go.click()
    qtbot.waitUntil(lambda: panel.message.isVisible(), timeout=5000)
    assert "https://www.sdrplay.com/api/" in panel.message.text() and "LIVE RF" in panel.badge.text()
    qtbot.wait(300)
    assert panel.frame is None and panel.source.currentData() == Source.LIVE_RF and panel.session.status.state is State.ERROR
    assert panel.go.text() == "Start"


def test_live_is_labelled_as_measured_and_not_calibrated(mock, panel, qtbot):
    begin(qtbot, panel)
    assert "LIVE RF" in panel.badge.text() and "not calibrated" in panel.badge.text() and "dBFS" in panel.badge.text()
    assert panel.spectrum.mark.text() == panel.waterfall.mark.text() == panel.badge.text()
    assert "RSP1B MOCK000001" in panel.state.text()
    shown = " ".join(v.text() for v in panel.results.values.values())
    assert "dBFS" in shown and "dBm" not in shown and "100.2500" in shown


def test_lost_device_dims_the_picture_and_keeps_the_label_honest(mock, panel, qtbot):
    begin(qtbot, panel)
    mock.dll.mock_plug(0)
    mock.dll.mock_mute(1)
    qtbot.waitUntil(lambda: panel.session.status.state is State.RECONNECTING, timeout=6000)
    panel._update_label()
    assert "no current data" in panel.badge.text() and "NO CURRENT DATA" in panel.spectrum.mark.text()
    assert panel.message.isVisible() and "Attempt" in panel.state.text()
    mock.dll.mock_mute(0)
    mock.dll.mock_plug(1)
    qtbot.waitUntil(lambda: panel.session.status.state is State.STREAMING, timeout=8000)
    qtbot.waitUntil(lambda: "measured" in panel.badge.text(), timeout=3000)


def test_simulation_is_labelled_and_replaces_everything(mock, panel, qtbot):
    begin(qtbot, panel)
    k = panel.source.findData(Source.SIMULATION)
    panel.source.setCurrentIndex(k)
    panel.source.activated.emit(k)  # as a person does it
    assert panel.frame is None and panel.badge.text() == "SIMULATION · no current data" and not panel.device.isVisible()
    qtbot.waitUntil(lambda: not mock.state("running"), timeout=3000)
    assert panel.frame is None and panel.session.status.state is State.STOPPED  # a change of source does not start anything
    begin(qtbot, panel)
    assert panel.badge.text().startswith("SIMULATION") and panel.frame.meta.source is Source.SIMULATION


def test_controls_reach_the_receiver(mock, panel, qtbot):
    begin(qtbot, panel)
    panel.center.setValue(100.4)
    qtbot.waitUntil(lambda: mock.dll.mock_tuned() == pytest.approx(100.4e6), timeout=3000)
    panel.ifgr.setValue(47)
    qtbot.waitUntil(lambda: mock.state("gain_reduction") == 47, timeout=3000)
    panel.lna.setCurrentIndex(7)
    panel.lna.activated.emit(7)
    qtbot.waitUntil(lambda: mock.state("lna") == 7, timeout=3000)
    panel.agc.setCurrentIndex(2)
    panel.agc.activated.emit(2)
    qtbot.waitUntil(lambda: mock.state("agc") == 2, timeout=3000)
    assert not panel.ifgr.isEnabled() and panel.setpoint.isEnabled()
    panel.rf_notch.setChecked(True)
    qtbot.waitUntil(lambda: mock.state("rf_notch") == 1, timeout=3000)
    k = panel.rate.findData(5_000_000)
    panel.rate.setCurrentIndex(k)
    panel.rate.activated.emit(k)
    qtbot.waitUntil(lambda: panel.frame.meta.sample_rate == 5e6, timeout=5000)
    assert panel.rate.currentData() == 5e6 and [panel.bandwidth.itemData(i) for i in range(panel.bandwidth.count())][-1] == 5000


def test_a_dragged_slider_does_not_flood_the_receiver(mock, panel, qtbot):
    begin(qtbot, panel)
    before = mock.calls("Update")
    for value in list(range(20, 60)) * 5:
        panel.ifgr.setValue(value)
    qtbot.waitUntil(lambda: mock.state("gain_reduction") == 59, timeout=3000)
    assert mock.calls("Update") - before <= 3


def test_analysis_cursors_and_markers(panel, qtbot):
    begin(qtbot, panel, Source.SIMULATION)
    k = panel.fft.findData(1024)
    panel.fft.setCurrentIndex(k)
    panel.fft.activated.emit(k)
    qtbot.waitUntil(lambda: panel.frame.meta.fft_size == 1024, timeout=3000)
    panel.cursors_on.setChecked(True)
    a, b = panel.spectrum.cursors
    a.setValue(99.4)
    b.setValue(99.6)
    panel.cursors_limit.setChecked(True)
    qtbot.waitUntil(lambda: 99.4e6 < panel.frame.measurements.peak_hz < 99.6e6, timeout=3000)
    assert "MHz" in panel.cursor_table.values["c.a"].text() and "dBFS" in panel.cursor_table.values["c.power"].text()
    panel.cursors_limit.setChecked(False)
    qtbot.waitUntil(lambda: panel.frame.measurements.peak_hz == pytest.approx(100e6, abs=1000), timeout=3000)
    for _ in range(12):
        panel.marker_at_peak()
    assert len(panel._markers) == 8 and panel.marker_text.text().count("MHz") == 8
    panel.center.setValue(500)
    qtbot.waitUntil(lambda: panel.marker_text.text().count("outside") == 8, timeout=3000)
    panel.clear_markers()
    assert not panel.spectrum.markers


def test_a_stalled_window_loses_no_samples(mock_path, qtbot, tmp_path):
    """The window stands still for three seconds at 5 MS/s. The engine is a process of its own, as in the program."""
    session = RfSession(library=str(mock_path))
    panel = RfMeasurementWidget(session)
    qtbot.addWidget(panel)
    panel.show()
    try:
        session.set_receiver(ReceiverConfig(sample_rate=5e6))
        panel.go.click()
        qtbot.waitUntil(lambda: panel.frame is not None and panel.last_performance.frames > 10, timeout=20_000)
        before = panel.last_performance
        time.sleep(3)
        session.refresh()
        qtbot.waitUntil(lambda: panel.last_performance.running_s > before.running_s + 3, timeout=5000)
        p = panel.last_performance
        assert p.lost == 0 and p.samples_received - before.samples_received > 2.8 * 5e6
        assert time.time() - panel.frame.meta.time_utc < 1.0  # current data, not a queue of old pictures
    finally:
        assert session.close()


def test_every_text_exists_in_both_languages_and_the_window_turns_around(panel, qtbot):
    from PySide6.QtCore import Qt

    assert all(len(v) == 2 and all(v) for v in TEXTS.values())
    begin(qtbot, panel, Source.SIMULATION)
    session = panel.session
    for code in ("OVERLOAD", "BUFFER_OVERFLOW", "NO_DEVICE"):
        session.notification.emit(Notification(code, Severity.WARNING, time.time(), {"samples": 5}))
    tr.set("he")
    assert panel.layoutDirection() is Qt.LayoutDirection.RightToLeft and panel.spectrum.layoutDirection() is Qt.LayoutDirection.LeftToRight
    assert panel.go.text() == "עצור" and "הדמיה" in panel.badge.text() and "מכשיר" in panel.message.text()


def test_files_and_settings(panel, qtbot, tmp_path):
    begin(qtbot, panel, Source.SIMULATION)
    panel.save_csv(str(tmp_path / "a.csv"))
    lines = (tmp_path / "a.csv").read_text(encoding="utf-8").splitlines()
    assert "# source: SIMULATION" in lines and "# calibrated: False" in lines and len([x for x in lines if x[0].isdigit()]) == 4096
    panel.save_report(str(tmp_path / "r.json"))
    assert json.loads((tmp_path / "r.json").read_text(encoding="utf-8"))["contract"] == 1
    for bad in ({}, {"receiver": 5, "top": "x"}, {"receiver": {"center_hz": "x", "sample_rate": 17, "agc": 3, "unknown": 1}, "analysis": {"window": None}}):
        panel.restore(bad)
    saved = {"receiver": {"center_hz": 433.5e6, "sample_rate": 5e6, "rf_notch": True}, "analysis": {"fft_size": 8192, "averages": 3}, "top": -40, "range": 80, "language": "he"}
    panel.restore(json.loads(json.dumps(saved)))
    assert (panel.center.value(), panel.rate.currentData(), panel.rf_notch.isChecked()) == (433.5, 5e6, True)
    assert (panel.fft.currentData(), panel.averages.value(), panel.top.value(), tr.language) == (8192, 3, -40, "he")


def test_choosing_each_source_shows_its_controls(panel):
    for source, device, file, receiver in ((Source.REPLAY, False, True, False), (Source.SIMULATION, False, False, True), (Source.LIVE_RF, True, False, True)):
        k = panel.source.findData(source)
        panel.source.setCurrentIndex(k)
        panel.source.activated.emit(k)
        assert (panel.device.isVisible(), panel.file.isVisible(), panel._groups["receiver"].isEnabled()) == (device, file, receiver)
        assert panel.session.status.source is source


def test_replay_in_the_window(panel, qtbot, tmp_path):
    begin(qtbot, panel, Source.SIMULATION)
    path = str(tmp_path / "a.rfrec")
    panel.session.client.start_recording(path)
    qtbot.wait(700)
    panel.go.click()
    qtbot.waitUntil(lambda: "RECORDING_SAVED" in [n.code for n in panel._messages], timeout=4000)
    panel.choose_file(path)
    assert not panel.go.isHidden() and not panel._groups["receiver"].isEnabled()
    panel.go.click()
    qtbot.waitUntil(lambda: panel.badge.text() == "REPLAY · recorded from SIMULATION", timeout=4000)


def test_window_remembers_settings_but_never_starts_by_itself(qtbot, tmp_path):
    for expected in (100.0, 145.5):
        window = MainWindow(RfSession(library="none", isolated=False), tmp_path)
        qtbot.addWidget(window)
        window.show()
        qtbot.wait(100)
        assert window.panel.center.value() == expected and window.session.client._worker is None
        window.panel.center.setValue(145.5)
        window.close()


def test_version_option(capsys):
    with pytest.raises(SystemExit) as e:
        main(["--version"])
    assert e.value.code == 0
