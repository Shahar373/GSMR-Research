"""What the engine expects of a source of samples."""

from __future__ import annotations

from typing import Protocol

from ..api import DeviceInfo, DriverInfo, ReceiverConfig, RfError, Severity


class SampleSource(Protocol):
    """All methods are called from one thread, the control thread of the engine. Samples arrive in the ring from another."""

    device: DeviceInfo | None
    driver: DriverInfo | None
    bandwidth_khz: int
    streaming: bool

    def start(self, config: ReceiverConfig) -> ReceiverConfig:
        """Open, configure and stream. Returns the settings in use, which may differ from the request. Raises RfError."""

    def apply(self, config: ReceiverConfig) -> ReceiverConfig: ...

    def poll(self) -> list[tuple[str, Severity, dict]]:
        """Regular work and news. Raises RfError when the device was lost."""

    def stop(self) -> None:
        """Stop and release everything. Never raises and may be called at any time."""

    def counters(self) -> dict: ...


__all__ = ["DeviceInfo", "DriverInfo", "ReceiverConfig", "RfError", "SampleSource", "Severity"]
