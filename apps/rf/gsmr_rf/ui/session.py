"""Qt signals for the results of the engine. This is the object that another Qt application connects to."""

from __future__ import annotations

from PySide6.QtCore import QObject, QTimer, Signal

from ..api import AnalysisConfig, ReceiverConfig, Source, State, Status
from ..client import RfClient

REFRESH_MS = 33


class RfSession(QObject):
    """Commands return at once. The window decides how often it draws; the engine does not wait for it."""

    status_changed = Signal(object)  # Status
    spectrum = Signal(object)  # SpectrumFrame, only the newest
    waterfall = Signal(list)  # list of WaterfallFrame
    notification = Signal(object)  # Notification
    devices = Signal(list)  # list of DeviceInfo
    performance = Signal(object)  # Performance

    def __init__(self, client: RfClient | None = None, parent: QObject | None = None, **options):
        super().__init__(parent)
        self.client = client or RfClient(**options)
        self.receiver, self.analysis = ReceiverConfig(), AnalysisConfig()
        self._timer = QTimer(self)
        self._timer.setInterval(REFRESH_MS)
        self._timer.timeout.connect(self.refresh)
        self._timer.start()
        self._settings = QTimer(self)  # a slider sends many values; the receiver gets at most about fifteen per second
        self._settings.setSingleShot(True)
        self._settings.setInterval(60)
        self._settings.timeout.connect(lambda: self.client.set_receiver(self.receiver))

    @property
    def status(self) -> Status:
        return self.client.status

    @property
    def running(self) -> bool:
        return self.status.state in (State.STARTING, State.STREAMING, State.RECONNECTING)

    def set_source(self, source: Source, argument: str | None = None) -> None:
        self.client.set_source(source, argument)

    def list_devices(self) -> None:
        self.client.list_devices()

    def start(self) -> None:
        self.flush()
        self.client.start()

    def stop(self) -> None:
        self.client.stop()

    def set_receiver(self, config: ReceiverConfig) -> None:
        self.receiver = config
        if not self._settings.isActive():
            self._settings.start()

    def flush(self) -> None:
        self._settings.stop()
        self.client.set_receiver(self.receiver)

    def set_analysis(self, config: AnalysisConfig) -> None:
        self.analysis = config
        self.client.set_analysis(config)

    def refresh(self) -> None:
        u = self.client.poll()
        if u.status:
            if u.status.receiver and u.status.state is State.STREAMING and not self._settings.isActive():
                self.receiver = u.status.receiver
            self.status_changed.emit(u.status)
        if u.devices is not None:
            self.devices.emit(u.devices)
        for n in u.notifications:
            self.notification.emit(n)
        if u.waterfall:
            self.waterfall.emit(u.waterfall)
        if u.spectrum:
            self.spectrum.emit(u.spectrum)
        if u.performance:
            self.performance.emit(u.performance)

    def close(self) -> bool:
        self._timer.stop()
        self._settings.stop()
        return self.client.close()
