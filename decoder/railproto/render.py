"""Plain text views of a result: tree, hexadecimal and binary dump."""

from __future__ import annotations

from .model import DecodeResult, Field

HEBREW = {
    "ACCEPTED": "תקין", "REJECTED": "נדחה", "UNSUPPORTED": "לא נתמך", "bits": "ביטים", "issues": "בעיות", "none": "אין",
    "specification": "מפרט", "system version": "גרסת מערכת", "container": "מקור", "result": "תוצאה",
}  # fmt: skip


def hexdump(data: bytes, width: int = 16) -> str:
    return "\n".join(f"{i:04x}  {data[i:i + width].hex(' '):<{width * 3 - 1}}" for i in range(0, len(data), width)).rstrip()


def bitdump(data: bytes, bit_length: int | None = None, width: int = 8) -> str:
    """Binary view with bit offsets. Bits after ``bit_length`` are not part of the data and are shown as dots."""
    n = len(data) * 8 if bit_length is None else bit_length
    bits = "".join(f"{b:08b}" for b in data)[:n].ljust(len(data) * 8, ".")
    octets = [bits[i:i + 8] for i in range(0, len(bits), 8)]
    return "\n".join(f"{i * 8:5d}  {' '.join(octets[i:i + width])}" for i in range(0, len(octets), width))


def _line(f: Field, level: int, hebrew: bool) -> str:
    position = f"{f.bit_offset:5d} {f.bit_length:5d}"
    indent = "  " * level
    label = f.label_he if hebrew else f.label
    if f.children or f.kind not in ("variable", "opaque", "unparsed", "padding", "filler"):
        return f"{position}  {indent}{f.name}{': ' + label if label else ''}"
    raw = f"0b{f.bits}" if f.raw is not None and f.bit_length <= 4 else f"{f.raw}" if f.raw is not None else ""
    mark = "" if f.valid else "  <-- INVALID"
    shown = f"  = {f.display}" if f.display and f.display != raw else ""
    return f"{position}  {indent}{f.name:<{max(1, 22 - 2 * level)}} {raw}{shown}{mark}" + (f"  [{label}]" if label else "")


def tree(result: DecodeResult, language: str = "en") -> str:
    """Bit offset, bit length and content of every node. ``language`` selects the descriptions; names stay English."""
    he = language == "he"

    def t(word: str) -> str:
        return HEBREW[word] if he else word

    out = [f"{result.protocol} {result.title}",
           f"{t('result')}: {t(str(result.verdict))}   {t('system version')}: {result.system_version or '-'}   {t('container')}: {result.container}   "
           f"{t('specification')}: {result.specification}   {result.bit_length} {t('bits')}", ""]  # fmt: skip

    def visit(f: Field, level: int) -> None:
        out.append(_line(f, level, he))
        for c in f.children:
            visit(c, level + 1)

    for f in result.fields:
        visit(f, 0)
    out += ["", f"{t('issues')}: {t('none') if not result.issues else ''}".rstrip()]
    out += [f"  {i.severity} {i.code} @{i.bit_offset}+{i.bit_length}: {i.detail}" + (f" [{i.clause}]" if i.clause else "") for i in result.issues]
    return "\n".join(line.rstrip() for line in out) + "\n"
