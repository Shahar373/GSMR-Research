"""Invented demo messages.

Each one illustrates a concept of railway radio at the level of an idea. Names, codes and contents are fictional.
``refs`` and ``questions`` name entries of the research repository that describe the real concept.
"""

from __future__ import annotations

from dataclasses import dataclass

LAYERS = ("RADIO", "LINK", "CONTROL", "SERVICE", "DATA")
CATEGORIES = ("BROADCAST", "MEASUREMENT", "ACCESS", "REGISTRATION", "MOBILITY", "GROUP_CALL", "ALERT", "DATA_SESSION",
              "LINK_STATE", "TEXT")  # fmt: skip
STATUSES = ("OK", "WARNING", "ERROR", "LOST")
DIRECTIONS = ("UL", "DL", "SYS")


@dataclass(frozen=True, slots=True)
class MessageDef:
    key: str
    code: int
    layer: str
    category: str
    direction: str
    elements: tuple[str, ...]
    refs: tuple[str, ...] = ()
    questions: tuple[str, ...] = ()

    @property
    def name(self) -> str:
        return f"DEMO_{self.key}"


_GROUP_REFS = ("REQ-SRV-001", "REQ-ARC-005", "REQ-ARC-006")
MESSAGES = {
    m.key: m
    for m in (
        MessageDef("CELL_BEACON", 0x0101, "RADIO", "BROADCAST", "DL", ("cell", "channel", "level"), ("REQ-SPE-005",)),
        MessageDef("LEVEL_REPORT", 0x0102, "RADIO", "MEASUREMENT", "UL", ("endpoint", "cell", "level", "position", "speed"),
                   ("REQ-RFP-005", "REQ-RFP-006"), ("RQ-2-05",)),
        MessageDef("ACCESS_REQUEST", 0x0201, "LINK", "ACCESS", "UL", ("endpoint", "channel", "attempt"), ("REQ-PHY-004",)),
        MessageDef("ACCESS_GRANT", 0x0202, "LINK", "ACCESS", "DL", ("endpoint", "channel", "result"), ("REQ-PHY-005",)),
        MessageDef("LINK_RETRY", 0x0203, "LINK", "LINK_STATE", "UL", ("endpoint", "attempt", "reason")),
        MessageDef("LINK_LOST", 0x0204, "LINK", "LINK_STATE", "SYS", ("endpoint", "reason", "level"),
                   ("REQ-MOB-004", "REQ-MOB-005")),
        MessageDef("LINK_RESTORED", 0x0205, "LINK", "LINK_STATE", "SYS", ("endpoint", "cell", "level"), ("REQ-ARC-008",),
                   ("RQ-1-03",)),
        MessageDef("ROLE_REGISTER", 0x0301, "CONTROL", "REGISTRATION", "UL", ("endpoint", "role"),
                   ("REQ-SRV-004", "REQ-SRV-005"), ("RQ-1-02",)),
        MessageDef("ROLE_CONFIRM", 0x0302, "CONTROL", "REGISTRATION", "DL", ("endpoint", "role", "result"),
                   ("REQ-SRV-005",)),
        MessageDef("CELL_CHANGE_ORDER", 0x0303, "CONTROL", "MOBILITY", "DL", ("endpoint", "cell", "target_cell", "channel"),
                   ("REQ-MOB-001",), ("RQ-2-02",)),
        MessageDef("CELL_CHANGE_DONE", 0x0304, "CONTROL", "MOBILITY", "UL", ("endpoint", "target_cell", "level"),
                   ("REQ-MOB-001", "REQ-MOB-002"), ("RQ-2-03",)),
        MessageDef("GROUP_CALL_START", 0x0401, "SERVICE", "GROUP_CALL", "DL", ("group", "cell", "priority"), _GROUP_REFS),
        MessageDef("TALKER_REQUEST", 0x0402, "SERVICE", "GROUP_CALL", "UL", ("endpoint", "group"), ("REQ-COD-003",)),
        MessageDef("TALKER_GRANT", 0x0403, "SERVICE", "GROUP_CALL", "DL", ("endpoint", "group", "result"), ("REQ-ARC-006",)),
        MessageDef("GROUP_CALL_END", 0x0404, "SERVICE", "GROUP_CALL", "DL", ("group", "reason"), ("REQ-SRV-001",)),
        MessageDef("ALERT_RAISE", 0x0405, "SERVICE", "ALERT", "UL", ("endpoint", "group", "priority"),
                   ("REQ-SRV-003", "REQ-SRV-006", "REQ-SRV-007"), ("RQ-1-05",)),
        MessageDef("ALERT_SPREAD", 0x0406, "SERVICE", "ALERT", "DL", ("group", "cell", "priority"), ("REQ-SRV-006",)),
        MessageDef("ALERT_CONFIRM", 0x0407, "SERVICE", "ALERT", "UL", ("endpoint", "group", "result"), ("REQ-SRV-013",)),
        MessageDef("TEXT_NOTE", 0x0408, "SERVICE", "TEXT", "DL", ("endpoint", "note")),
        MessageDef("SESSION_OPEN", 0x0501, "DATA", "DATA_SESSION", "UL", ("endpoint", "channel"),
                   ("REQ-DAT-001", "REQ-DAT-005"), ("RQ-F-01",)),
        MessageDef("SESSION_ACCEPT", 0x0502, "DATA", "DATA_SESSION", "DL", ("endpoint", "result"), ("REQ-DAT-005",)),
        MessageDef("DATA_UP", 0x0503, "DATA", "DATA_SESSION", "UL", ("endpoint", "block", "payload"),
                   ("REQ-DAT-002", "REQ-DAT-012")),
        MessageDef("DATA_DOWN", 0x0504, "DATA", "DATA_SESSION", "DL", ("endpoint", "block", "payload"),
                   ("REQ-DAT-002", "REQ-DAT-003")),
        MessageDef("SESSION_CLOSE", 0x0505, "DATA", "DATA_SESSION", "UL", ("endpoint", "reason"), ("REQ-DAT-006",)),
    )
}  # fmt: skip
CODES = {m.code: m.name for m in MESSAGES.values()}
