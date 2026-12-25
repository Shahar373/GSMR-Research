"""Language files and text rendering, without Qt."""

from __future__ import annotations

from ..core.events import Event
from . import en, he

LANGUAGES = {"en": en.STRINGS, "he": he.STRINGS}
RTL = {"he"}
# Isolates keep identifiers and numbers left to right inside Hebrew sentences.
LRI, PDI = "\u2066", "\u2069"


def ltr(value: object) -> str:
    return f"{LRI}{value}{PDI}"


def text(lang: str, key: str, **values) -> str:
    template = LANGUAGES[lang][key]
    if not values:
        return template
    if lang in RTL:
        values = {k: ltr(v) for k, v in values.items()}
    return template.format(**values)


def _shown(lang: str, args: dict) -> dict:
    strings = LANGUAGES[lang]
    out = {}
    for key, value in args.items():
        if key == "level":
            value = f"{value:.1f} dB (sim)"
        elif key in ("result", "reason"):
            value = strings.get(f"{key}.{value}", value)
        out[key] = value if lang not in RTL or key in ("result", "reason") else ltr(value)
    return out


def describe(lang: str, event: Event) -> str:
    """One sentence about an event. Kept in the event's cache, because tables ask for it often."""
    cached = event.cache.get(lang)
    if cached is None:
        cached = LANGUAGES[lang][f"msg.{event.msg}.d"].format_map(_Args(_shown(lang, event.args)))
        event.cache[lang] = cached
    return cached


class _Args(dict):
    def __missing__(self, key):
        return "?"
