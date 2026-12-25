"""Structured JSON for messages and findings, with a lossless way back."""

from __future__ import annotations

import json
from dataclasses import asdict
from typing import Any

from .codec import DecodeResult
from .issues import error
from .model import Message, Unknown, Version

NOTICE = "Fictional FERN message. Not GSM, GSM-R, ETCS or any real protocol."


def message_to_dict(message: Message) -> dict[str, Any]:
    return {
        "name": message.name,
        "version": list(message.version),
        "fields": message.fields,
        "unknown": [{"tag": u.tag, "raw_hex": u.raw.hex()} for u in message.unknown],
    }


def message_from_dict(data: dict[str, Any]) -> Message:
    try:
        major, minor = data["version"]
        unknown = tuple(Unknown(u["tag"], bytes.fromhex(u["raw_hex"])) for u in data["unknown"])
        return Message(data["name"], data["fields"], Version(major, minor), unknown)
    except (KeyError, TypeError, ValueError) as exc:
        raise error("JSON_INVALID", "message", str(exc)) from exc


def to_json(result: DecodeResult) -> str:
    return json.dumps(
        {
            "schema": "fern-report/1",
            "fictional": True,
            "notice": NOTICE,
            "ok": result.ok,
            "message": message_to_dict(result.message) if result.message else None,
            "issues": [asdict(i) for i in result.issues],
        },
        indent=2,
        ensure_ascii=False,
    )
