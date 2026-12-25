"""EIRENE numbers: structure and meaning of the digits [EIRENE-SRS, 9], and the element that presents them [EIRENE-SRS, 11.5]."""

from __future__ import annotations

from dataclasses import dataclass

from ..bits import BitReader
from ..model import DecodeResult, Field, Issue, Severity

SPEC = "EIRENE-SRS"

# Own short wording; the code points are those of the tables named in the clause.
CALL_TYPES = {
    "2": "train function number", "3": "engine function number", "4": "coach function number", "50": "group call", "51": "broadcast call",
    "6": "maintenance and shunting team", "7": "train controller", "8": "mobile subscriber number",
}  # fmt: skip
ON_TRAIN = {
    0: "spare alarm", 1: "leading driver", 2: "driver 2", 3: "driver 3", 4: "driver 4", 5: "driver 5, for banking", 6: "fax", 7: "intercom",
    8: "public address", 10: "chief conductor", 11: "second conductor", 12: "third conductor", 13: "fourth conductor", 20: "head of catering",
    30: "head of railway security", 40: "ERTMS/ETCS", 50: "train-borne recorder", 51: "diagnostics", 52: "train data bus",
    53: "train location system", 60: "recorded passenger information", 61: "passenger information display",
}  # fmt: skip
CONTROLLERS = {
    1: "primary controller", 2: "secondary controller", 3: "power supply controller", 4: "switchman", 5: "platform inspector",
    6: "railway undertaking dispatcher", 7: "technical inspector", 8: "train preparation", 9: "emergency manager",
}  # fmt: skip
GROUPS = {
    200: "high priority call between drivers in the area", 299: "railway emergency call, trains", 500: "shunting, default group",
    530: "station and security staff, default group", 539: "station and security staff, high priority",
    555: "operational call to drivers in the area", 560: "trackside maintenance, default group", 569: "trackside maintenance, high priority",
    570: "controllers, default group", 579: "controllers, high priority", 599: "railway emergency call, shunting",
} | {n: "local operational communication" for n in range(250, 270)} | {n: "train preparation" for n in range(270, 280)} | {
    n: f"dedicated shunting group {n - 500}" for n in range(501, 530)}  # fmt: skip
BROADCASTS = {203: "public address in several trains", 550: "railway undertaking to train public address"} | {
    n: "public address in several trains, national use" for n in range(221, 230)}  # fmt: skip
SHORT_CODES = {"1199": "emergency manager", "1612": "confirmation of high priority and emergency calls", "1700": "driver safety device", "1777": "train ready",
               "1600": "railway security staff"}  # fmt: skip
CELL_CODES = {"12": "primary controller", "13": "secondary controller", "14": "power supply controller", "15": "RBC, circuit switched"}


@dataclass(frozen=True, slots=True)
class Part:
    name: str
    start: int  # position of the first digit
    digits: str
    meaning: str
    clause: str
    valid: bool = True


@dataclass(frozen=True, slots=True)
class Number:
    digits: str
    kind: str
    parts: tuple[Part, ...]
    problems: tuple[str, ...] = ()

    @property
    def valid(self) -> bool:
        return not self.problems


class _Parts:
    def __init__(self, digits: str, start: int = 0):
        self.digits, self.position, self.parts, self.problems = digits, start, [], []

    def take(self, name: str, count: int, meaning: str, clause: str, known: bool = True) -> str:
        text = self.digits[self.position:self.position + count]
        if text or count:
            self.parts.append(Part(name, self.position, text, meaning, f"{SPEC}, {clause}", known and len(text) == count))
        if len(text) != count:
            self.problems.append(f"{name} needs {count} digits, {len(text)} present")
        self.position += len(text)
        return text


def _function(p: _Parts, table: dict[int, str], clause: str, count: int = 2) -> None:
    code = p.digits[p.position:p.position + count]
    p.take("Function code", count, table.get(int(code), "reserved") if len(code) == count else "", clause)


def parse(digits: str, international: bool = False) -> Number:
    """Split a dialled number. Digits alone do not show whether an International Code precedes the national number, so
    the caller states it. Codes that the tables reserve are named "reserved" and are not treated as errors."""
    if not (digits.isascii() and digits.isdecimal()):
        return Number(digits, "unknown", (), ("only the digits 0 to 9 are part of the numbering plan",))
    p = _Parts(digits)
    prefix = ""
    if international:
        p.take("International code", 3, "GSM-R network", "9.6.4")
        prefix = "international, "
    rest = digits[p.position:]
    left = len(rest)
    if rest == "112" and not international:
        p.take("Short code", 3, "European emergency number", "9.8.5")
        return Number(digits, "short code", tuple(p.parts))
    if rest[:1] == "1":
        code = rest[:4]
        if code[:2] in CELL_CODES:
            detail = "" if code[2:] == "00" else f", location {code[2:]} inside the cell"
            meaning = f"location dependent: {CELL_CODES[code[:2]]}{detail}"
        elif code[:3] == "162":
            meaning = "technical inspector"
        elif code[:3] == "163":
            meaning = "train preparation"
        else:
            meaning = SHORT_CODES.get(code) or ("controller-originated group call" if "1701" <= code <= "1720" and len(code) == 4 else "reserved")
        p.take("Short code", 4, meaning, "9.8.4")
        kind = "short code"
    elif rest[:2] in ("50", "51"):
        kind = CALL_TYPES[rest[:2]]
        p.take("Call type", 2, kind, "9.5.4, Table 9-1")
        p.take("Service area", 5, "allocated nationally", "9.9.2")
        group = digits[p.position:p.position + 3]
        table = GROUPS if rest[:2] == "50" else BROADCASTS
        p.take("Group ID", 3, table.get(int(group), "reserved") if len(group) == 3 else "", f"9.5.4, Table {'9-8' if rest[:2] == '50' else '9-8i'}")
    elif rest[:1] in ("2", "3", "4"):
        kind = CALL_TYPES[rest[0]]
        p.take("Call type", 1, kind, "9.5.4, Table 9-1")
        user = left - 3
        name, table, allowed = {"2": ("Train number", "9-2", range(5, 9)), "3": ("Engine number", "9-3", range(8, 9)),
                                "4": ("Coach number", "9-4", range(9, 10))}[rest[0]]  # fmt: skip
        if user not in allowed:
            p.problems.append(f"{name.lower()} has {max(user, 0)} digits, allowed are {allowed.start} to {allowed.stop - 1}" if len(allowed) > 1 else
                              f"{name.lower()} has {max(user, 0)} digits, required are {allowed.start}")  # fmt: skip
        text = p.take(name, max(0, user), "", f"9.5.4, Table {table}")
        if rest[0] == "2" and len(text) > 5 and text[0] == "0":
            p.problems.append("a train number of more than five digits must not begin with 0")
        _function(p, ON_TRAIN, "9A.2, Table 9A-1")
    elif rest[:1] == "6":
        kind = CALL_TYPES["6"]
        p.take("Call type", 1, kind, "9.5.4, Table 9-1")
        p.take("Location number", 5, "allocated nationally", "9.5.4")
        team = p.take("Team type", 1, {"5": "shunting team"}.get(digits[p.position:p.position + 1], "reserved"), "9.5.4, Table 9-5")
        y = digits[p.position:p.position + 1]
        role = ("shunting leader" if y == "0" else "team member" if y in "123" else "train driver" if y == "4" else "national use") if team == "5" and y else "reserved"
        p.take("Team member", 1, role, "9A.3, Table 9A-2")
        p.take("Team number", 2, "default group" if digits[p.position:p.position + 2] == "00" else "", "9A.3, Table 9A-2")
    elif rest[:1] == "7":
        kind = CALL_TYPES["7"]
        p.take("Call type", 1, kind, "9.5.4, Table 9-1")
        p.take("Location number", 5, "allocated nationally", "9.5.4")
        _function(p, CONTROLLERS, "9.5.4, Table 9-7")
    elif rest[:1] == "8":
        kind = CALL_TYPES["8"]
        p.take("Call type", 1, kind, "9.5.4, Table 9-1")
        p.take("Subscriber number", max(1, left - 1), "", "9.5.4")
    elif rest[:3] in ("900", "901") and not international:
        kind = "breakout code"
        p.take("Breakout code", 3, "another GSM-R network" if rest[:3] == "900" else "private railway network", "9.10.1")
        if rest[:3] == "900":
            inner = parse(digits[3:], True)
            moved = tuple(Part(x.name, x.start + 3, x.digits, x.meaning, x.clause, x.valid) for x in inner.parts)
            return Number(digits, f"breakout code, {inner.kind}", (*p.parts, *moved), inner.problems)
        p.take("Private number", max(1, left - 3), "not defined here", "9.10.1")
    else:
        kind = "not covered"
        p.problems.append("call type is reserved or belongs to an external network" if rest else "no digits")
    if p.position < len(digits):
        p.take("Extra digits", len(digits) - p.position, "", "9.5.4", False)
        if kind != "not covered":
            p.problems.append("digits after the end of the number")
    if len(digits) > 15:
        p.problems.append("more than 15 digits; the numbering plan assumes at most 15 [9.1.3]")
    return Number(digits, prefix + kind, tuple(p.parts), tuple(p.problems))


def route(short_code: str, cell: str, table: dict[tuple[str, str], str]) -> str | None:
    """Cell dependent routing of a short code [EIRENE-SRS, 11.7.2]: ``table`` maps (cell, short code) to a number.

    The table belongs to the network and is not standardised; laboratory tables use invented cells. An entry for a location
    inside the cell falls back to the default entry of the cell (last digits 00), which is a choice of this model.
    """
    if short_code[:2] not in CELL_CODES or len(short_code) != 4:
        return None
    return table.get((cell, short_code)) or table.get((cell, short_code[:2] + "00"))


def decode_functional_number(data: bytes) -> DecodeResult:
    """User-user element that presents a functional number in call set-up [EIRENE-SRS, 11.5.5 and 11.5.6].

    The unit of the inner length and the filler for an odd number of digits are not stated there; the document that defines
    them ("Usage of the UUIE in the GSM-R environment") was not available. Octets are assumed, and a filler is reported.
    """
    r = BitReader(data)
    fields: list[Field] = []
    issues: list[Issue] = []

    def issue(code, severity, start, length, detail, clause="11.5.5"):
        issues.append(Issue(code, severity, start, length, detail, f"{SPEC}, {clause}"))

    def octet(name, value_text, label, label_he, expected=None):
        raw = r.read(8)
        ok = expected is None or raw == expected
        fields.append(Field(name, "variable", r.pos - 8, 8, raw, raw, "", value_text if ok else "unexpected value", ok, f"{SPEC}, 11.5.5", (), label, label_he))
        if not ok:
            issue("INVALID_VALUE", Severity.ERROR, r.pos - 8, 8, f"{name} is {raw}, expected {expected}")
        return raw

    number = None
    if r.left < 40:
        issue("TRUNCATED", Severity.ERROR, 0, r.left, "the element needs at least five octets")
    else:
        octet("Element identifier", "defined in GSM 04.08, not checked", "User-User information element identifier", "מזהה אלמנט המידע")
        length = octet("Length", "octets that follow", "Length of the user-user contents", "אורך תוכן האלמנט")
        if length != len(data) - 2:
            issue("ELEMENT_LENGTH", Severity.ERROR, 8, 8, f"length {length}, but {len(data) - 2} octets follow")
        discriminator = octet("Protocol discriminator", "user-specific", "User-User protocol discriminator", "מבחין הפרוטוקול", 0)
        tag = octet("Tag", "presentation of functional identity", "Meaning of the contents", "משמעות התוכן", 5)
        count = octet("Number length", "octets, unit assumed", "Length of the functional number", "אורך המספר הפונקציונלי")
        if discriminator == 0 and tag == 5:
            if count == 0 and r.left == 0:
                issue("NO_NUMBER", Severity.INFO, 32, 8, "no functional number is available", "11.5.6")
            if count * 8 != r.left:
                issue("NUMBER_LENGTH", Severity.ERROR, 32, 8, f"{count} octets of digits stated, {r.left // 8} present")
            start, n = r.pos, min(count, r.left // 8)
            digits = "".join(f"{b & 15:X}{b >> 4:X}" for b in data[start // 8:start // 8 + n])  # digit 1 is in bits 1 to 4
            if n:
                bare = digits.removesuffix("F")
                if bare != digits:
                    issue("FILLER", Severity.WARNING, start + 8 * n - 8, 8, "F after an odd number of digits; the filler is not defined in the SRS")
                ok = bare.isdecimal()
                number = parse(bare, True) if ok else None
                fields.append(Field("Functional number", "variable", start, 8 * n, int.from_bytes(data[start // 8:start // 8 + n], "big"), bare, "",
                                    number.kind if number else "digit outside 0-9", ok, f"{SPEC}, 11.5.5", (), "International EIRENE number", "מספר EIRENE בין-לאומי"))  # fmt: skip
                if not ok:
                    issue("INVALID_VALUE", Severity.ERROR, start, 8 * n, "digit outside 0-9")
                for problem in number.problems if number else ():
                    issue("NUMBER_STRUCTURE", Severity.WARNING, start, 8 * n, problem, "9.6.4")
                r.pos += 8 * n
    if r.left:
        fields.append(Field("(not parsed)", "unparsed", r.pos, r.left, valid=False, label="Could not be interpreted", label_he="לא ניתן לפענוח"))
    return DecodeResult("GSM-R voice", "UUIE", "Presentation of a functional number", SPEC, "", bytes(data), len(data) * 8, fields, issues)


def encode_functional_number(digits: str, element: int) -> bytes:
    """Make a laboratory fixture for ``decode_functional_number``."""
    if not (digits.isascii() and digits.isdecimal() or digits == ""):
        raise ValueError("digits only")
    d = digits + "F" * (len(digits) % 2)
    number = bytes(int(d[i + 1] + d[i], 16) for i in range(0, len(d), 2))
    return bytes([element, 3 + len(number), 0, 5, len(number)]) + number
