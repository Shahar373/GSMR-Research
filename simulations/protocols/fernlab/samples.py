"""Artificial messages used by the demonstration and the tests."""

from __future__ import annotations

from .model import Message, Version

SAMPLES: dict[str, Message] = {
    "greeting": Message("GREETING", {"station": "Orchid House", "software": {"name": "trellis", "build": 7}}),
    "report": Message(
        "REPORT",
        {
            "station": "Fern Gully",
            "reading": [
                {"sensor": 1, "kind": "moisture", "level": 412},
                {"sensor": 2, "kind": "light", "level": 88},
            ],
            "note": "Mist at dawn – bed 3 looks thirsty",
        },
    ),
    "order": Message("WATER_ORDER", {"order": 1001, "bed": 3, "litres": 25, "urgency": "soon"}),
    "order_old": Message("WATER_ORDER", {"order": 1002, "bed": 4, "litres": 5}, Version(1, 0)),
    "refusal": Message("ORDER_RESULT", {"order": 1001, "outcome": "refused", "reason": "Rain barrel is empty"}),
}
