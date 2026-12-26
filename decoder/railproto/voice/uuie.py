"""User-user element of GSM-R calls: functional number and other tags [TS-102610, 4 and 5].

The element is part of call set-up and release. Input is the element alone, as a fixture; no layer 3 message is read here.
Contents that the document leaves to another one (train position, alphabets of plain text) stay undecoded.
"""

from __future__ import annotations

from collections.abc import Callable

from ..bits import BitReader
from ..model import DecodeResult, Field, Issue, Severity
from .numbering import parse

SPEC = "TS-102610"
MOBILE, NETWORK = "mobile", "network"
ERROR, WARNING, INFO = Severity.ERROR, Severity.WARNING, Severity.INFO
MAX_CONTENT = 32  # octets after the protocol discriminator

PRIORITIES = {0: "no priority given", 1: "eMLPP 4, railway information", 2: "eMLPP 3, railway operation", 3: "eMLPP 2, public emergency and group calls",
              4: "eMLPP 1, command and control", 5: "eMLPP 0, railway emergency"}  # fmt: skip
CAUSES = {0x01: "mobile lost power", 0x02: "radio link error", 0x10: "left by the user"}
UPDATES = {0: "no update since registration", 1: "by the user", 2: "by USSD", 3: "by balise"}
VALIDATIONS = {0: "none since the last update", 1: "all successful", 2: "at least one failed"}
ANSWERS = {0x00: "ACK, no error", 0x01: "NACK-1, error, to be repeated", 0x80: "NACK-2, fatal error, not to be repeated"}


def digits_of(data: bytes) -> str:
    """Digit 1 is in bits 1 to 4 of the first octet, digit 2 in bits 5 to 8."""
    return "".join(f"{b & 15:X}{b >> 4:X}" for b in data)


class _Element:
    def __init__(self, data: bytes, sender: str):
        self.data, self.sender, self.r = data, sender, BitReader(data)
        self.fields: list[Field] = []
        self.issues: list[Issue] = []

    def issue(self, code: str, severity: Severity, start: int, bits: int, detail: str, clause: str) -> None:
        self.issues.append(Issue(code, severity, start, bits, detail, f"{SPEC}, {clause}"))

    def put(self, out: list[Field], name: str, bits: int, label: str, label_he: str, clause: str,
            read: Callable[[int], tuple] = lambda raw: (raw, "", "", True), kind: str = "variable") -> int:  # fmt: skip
        """Read one field. ``read`` turns the raw value into value, unit, text and validity."""
        start, raw = self.r.pos, self.r.read(bits)
        value, unit, text, valid = read(raw)
        out.append(Field(name, kind, start, bits, raw, value, unit, text, valid, f"{SPEC}, {clause}", (), label, label_he))
        if not valid:
            self.issue("INVALID_VALUE", ERROR, start, bits, f"{name}: {text}", clause)
        return raw

    # ---- contents of the tags; each reads exactly ``n`` octets or leaves the rest to ``tag``
    def number(self, out, n):
        if n == 0:
            self.issue("NO_NUMBER", INFO, self.r.pos - 8, 8, "no functional number is available", "5.1")
            return
        octets = self.data[self.r.pos // 8 : self.r.pos // 8 + n]
        digits = digits_of(octets).removesuffix("F")
        ok = digits.isdecimal()
        found = parse(digits, True) if ok else None
        start = self.r.pos
        self.put(out, "Functional number", 8 * n, "International functional number", "מספר פונקציונלי בין-לאומי", "5.1",
                 lambda _: (digits, "", found.kind if found else "digit outside 0-9 or more than one filler", ok))  # fmt: skip
        for problem in found.problems if found else ():
            self.issues.append(Issue("NUMBER_STRUCTURE", WARNING, start, 8 * n, problem, "EIRENE-SRS, 9.6.4"))

    def confirmation(self, out, n):
        def time(raw, size):
            return round(int.from_bytes(raw.to_bytes(size, "big"), "little") * 0.1, 1), "s", "low octet first", True

        def cause(raw):
            known = [text for bit, text in CAUSES.items() if raw & bit]
            reserved = raw & ~0x13
            return None, "", ", ".join(known + ["reserved bits set"] * bool(reserved)) or "no error", not reserved

        self.put(out, "T_DUR", 24, "Duration of the call", "משך השיחה", "5.2.1", lambda raw: time(raw, 3))
        self.put(out, "T_REL", 32, "Time from the end of the call to this message", "הזמן מסיום השיחה עד הודעה זו", "5.2.1", lambda raw: time(raw, 4))
        self.put(out, "PL_CALL", 8, "Priority of the call", "עדיפות השיחה", "5.2.1", lambda raw: (None, "", PRIORITIES.get(raw, "not defined"), raw in PRIORITIES))
        self.put(out, "CAUSE", 8, "Reason for the end of the call", "סיבת סיום השיחה", "5.2.1", cause)
        self.digits(out, "GC_REF", 8, "Group call reference", "מזהה השיחה הקבוצתית", "5.2.1")

    def digits(self, out, name, count, label, label_he, clause):
        text = digits_of(self.data[self.r.pos // 8 : self.r.pos // 8 + count // 2])
        self.put(out, name, 4 * count, label, label_he, clause, lambda _: (text, "", "" if text.isdecimal() else "digit outside 0-9", text.isdecimal()))

    def emergency(self, out, n):
        def sectors(raw):
            found = [str(k + 1) for k in range(8) if raw >> k & 1]
            return None, "", "active: " + ", ".join(found) if found else "none active", True

        c = "5.2.3"
        self.put(out, "Sector ID 1 to 8", 8, "eREC sectors 1 to 8", "מגזרי eREC‏ 1 עד 8", c, sectors)
        self.put(out, "Spare", 1, "Spare bit", "סיבית שמורה", c, lambda raw: (raw, "", "" if not raw else "should be 0", not raw))
        self.put(out, "eREC Join", 1, "Whether the mobile joined the call", "האם המכשיר הצטרף לשיחה", c, lambda raw: (None, "", "joined" if raw else "not joined", True))
        self.put(out, "Validation status", 2, "Validation of the sectors", "אימות המגזרים", c, lambda raw: (None, "", VALIDATIONS.get(raw, "reserved"), raw in VALIDATIONS))
        self.put(out, "Update method", 3, "How the sectors were last updated", "אופן עדכון המגזרים האחרון", c, lambda raw: (None, "", UPDATES.get(raw, "reserved"), raw in UPDATES))
        self.put(out, "Sector ID 9", 1, "eREC sector 9", "מגזר eREC‏ 9", c, lambda raw: (None, "", "active" if raw else "not active", True))

    def enhanced(self, out, n):
        """Bit fields that are not aligned to octets [TS-102610, 5.3, Table 3]."""
        c, end = "5.3", self.r.pos + 8 * n

        def present(name, label, label_he):
            return self.put(out, name, 1, label, label_he, c, lambda raw: (None, "", "present" if raw else "absent", True))

        def digit(raw):
            return raw, "", "filler" if raw == 15 else "" if raw < 10 else "not a digit", raw < 10 or raw == 15

        if present("Text present", "Whether a text follows", "האם מופיע טקסט"):
            count = self.put(out, "Length of text", 5, "Number of characters", "מספר התווים", c)
            for _ in range(count):
                if end - self.r.pos < 8:
                    self.issue("TRUNCATED", ERROR, self.r.pos, end - self.r.pos, "the text is longer than the tag", c)
                    return
                self.put(out, "Character", 8, "Character of the text", "תו מתוך הטקסט", c, lambda raw: (chr(raw), "", "", raw < 128))
        for name, label, label_he, items in (
            ("Network present", "Whether a network identity follows", "האם מופיע מזהה רשת", ("MCC digit 1", "MCC digit 2", "MCC digit 3", "MNC digit 1", "MNC digit 2", "MNC digit 3")),
            ("Call type present", "Whether a call type follows", "האם מופיע סוג שיחה", ("Call type digit 2", "Call type digit 1")),
        ):  # fmt: skip
            if end - self.r.pos < 1:
                self.issue("TRUNCATED", ERROR, end, 0, "the tag ends before its last flag", c)
                return
            if present(name, label, label_he):
                if end - self.r.pos < 4 * len(items):
                    self.issue("TRUNCATED", ERROR, self.r.pos, end - self.r.pos, "the digits are longer than the tag", c)
                    return
                for item in items:
                    self.put(out, item, 4, "Digit of the identity", "ספרה של המזהה", c, digit)
        if left := end - self.r.pos:
            self.put(out, "Spare bits", left, "Filling up to the next octet", "השלמה לאוקטט הבא", c, lambda raw: (None, "", "" if not raw else "should be 0", not raw), "padding")

    def text(self, out, n):
        self.put(out, "Alphabet indicator", 8, "Alphabet of the text, defined in TS 23.038", "האלפבית של הטקסט, מוגדר ב-TS 23.038", "5.4")
        self.opaque(out, n - 1, "5.4", "Text, not decoded", "טקסט, לא פוענח")

    def opaque(self, out, n, clause, label="Content that is not decoded", label_he="תוכן שלא פוענח"):
        if n:
            out.append(Field("(undefined content)", "opaque", self.r.pos, 8 * n, clause=f"{SPEC}, {clause}", label=label, label_he=label_he))
            self.issue("UNDEFINED_CONTENT", INFO, self.r.pos, 8 * n, "the document that defines this content was not used", clause)
            self.r.pos += 8 * n

    # ---- structure
    def tag(self) -> bool:
        """Read one tag. False if the rest of the element cannot be separated."""
        start, out = self.r.pos, []
        code = self.data[start // 8]
        name, name_he, clause, sizes, content = TAGS.get(code, ("Unknown tag", "תג לא מוכר", "4.3", None, None))
        national = code > 127
        self.fields.append(Field(f"Tag {code}", "packet", start, 0, clause=f"{SPEC}, {clause}", label=name, label_he=name_he, children=out))
        good = True
        self.put(out, "Tag", 8, "Meaning of the contents", "משמעות התוכן", "4.3", lambda raw: (raw, "", "national use" if national else name, True))
        if code == 2 and self.sender == NETWORK:  # the only content without a length field
            if self.r.left >= 8:
                self.put(out, "ACK/CAUSE", 8, "Answer of the collecting device", "תשובת ההתקן האוסף", "5.2.2",
                         lambda raw: (None, "", ANSWERS.get(raw, "reserved"), raw in ANSWERS))  # fmt: skip
            else:
                self.issue("TRUNCATED", ERROR, self.r.pos, 0, "the answer is missing", "5.2.2")
        elif self.r.left < 8:
            self.issue("TRUNCATED", ERROR, self.r.pos, 0, "the length of the tag is missing", "4.2")
            good = False
        else:
            n = self.put(out, "Length", 8, "Octets of content", "אורך התוכן באוקטטים", "4.2", lambda raw: (raw, "octets", "", True))
            end = self.r.pos + 8 * n
            if n * 8 > self.r.left:
                self.issue("TAG_LENGTH", ERROR, self.r.pos - 8, 8, f"{n} octets stated, {self.r.left // 8} present", "4.2")
                good = False
            elif content is None:
                if code not in TAGS:
                    self.issue("UNKNOWN_TAG", INFO if national else WARNING, start, 8, f"tag {code} is not defined here; its length is used to go on", "4.3")
                self.opaque(out, n, clause)
            elif sizes is not None and n not in sizes:
                self.issue("TAG_LENGTH", ERROR, self.r.pos - 8, 8, f"{n} octets stated, the layout has {' or '.join(map(str, sizes))}", clause)
            else:
                content(self, out, n)
            if good and self.r.pos < end:
                out.append(Field("(not parsed)", "unparsed", self.r.pos, end - self.r.pos, valid=False, label="Could not be interpreted", label_he="לא ניתן לפענוח"))
                self.r.pos = end
        self.fields[-1].bit_length = self.r.pos - start
        return good

    def run(self) -> DecodeResult:
        r = self.r
        if r.left < 24:
            self.issue("TRUNCATED", ERROR, 0, r.left, "the element needs at least three octets", "4.1")
        else:
            self.fields.append(Field("Header", "header", 0, 24, clause=f"{SPEC}, 4.1", label="Element header", label_he="כותרת האלמנט"))
            out = self.fields[0].children
            self.put(out, "Element identifier", 8, "User-user information element identifier", "מזהה אלמנט המידע", "4.1", lambda raw: (raw, "", "defined in GSM 04.08, not checked", True))
            length = self.put(out, "Length", 8, "Length of the user-user contents", "אורך תוכן האלמנט", "4.1", lambda raw: (raw, "octets", "", True))
            kind = self.put(out, "Protocol discriminator", 8, "User-user protocol discriminator", "מבחין הפרוטוקול", "4.1",
                            lambda raw: (None, "", {0: "user-specific", 4: "IA5 characters"}.get(raw, "not used in GSM-R"), raw in (0, 4)))  # fmt: skip
            present = len(self.data) - 2
            if length != present:
                self.issue("ELEMENT_LENGTH", ERROR, 8, 8, f"length {length}, but {present} octets follow", "4.1")
            if present - 1 > MAX_CONTENT:
                self.issue("ELEMENT_SIZE", ERROR, 24, r.left, f"{present - 1} octets of content, at most {MAX_CONTENT} are allowed", "4.1")
            if kind == 0:
                while r.left and self.tag():
                    pass
                self.order()
            elif kind == 4:
                self.initiator()
        if r.left:
            self.fields.append(Field("(not parsed)", "unparsed", r.pos, r.left, valid=False, label="Could not be interpreted", label_he="לא ניתן לפענוח"))
        titles = [f.label for f in self.fields if f.kind == "packet"]
        return DecodeResult("GSM-R voice", "UUIE", "User-user element: " + (", ".join(titles) or "no tag"), SPEC, "", bytes(self.data), len(self.data) * 8, self.fields, self.issues)

    def order(self) -> None:
        tags = [int(f.name[4:]) for f in self.fields if f.kind == "packet"]
        if 5 in tags[1:] and not (tags[0] in (2, 3) and tags[1] == 5):
            f = [f for f in self.fields if f.name == "Tag 5"][-1]
            self.issue("TAG_ORDER", WARNING, f.bit_offset, 8, "the functional number comes first, or directly after a confirmation of a high priority call", "7.1.1")

    def initiator(self) -> None:
        """Number of the initiator of an emergency call after the network expanded it to 12 characters."""
        n = self.r.left // 8
        if not n:
            self.issue("TRUNCATED", ERROR, self.r.pos, 0, "the number is missing", "6.3")
            return
        text = self.data[3:].decode("latin-1")
        ok = n == 12 and text.isascii() and text.isdecimal()
        self.put(self.fields, "Initiator number", 8 * n, "Functional number without International Code, with leading zeros",
                 "מספר פונקציונלי ללא קידומת בין-לאומית, עם אפסים מובילים", "6.3", lambda _: (text if ok else None, "", "" if ok else "12 digits are expected", ok))  # fmt: skip


TAGS = {  # tag: name, Hebrew name, clause, allowed lengths, content
    2: ("Confirmation of a high priority call by a receiver", "אישור שיחה בעדיפות גבוהה מצד המקבל", "5.2", (13,), _Element.confirmation),
    3: ("Confirmation of a high priority call by the initiator", "אישור שיחה בעדיפות גבוהה מצד היוזם", "5.2", (13,), _Element.confirmation),
    4: ("eREC extension of the confirmation", "הרחבת eREC לאישור", "5.2.3", (2,), _Element.emergency),
    5: ("Presentation of a functional number", "הצגת מספר פונקציונלי", "5.1", None, _Element.number),
    6: ("Location for enhanced location dependent addressing", "מיקום לניתוב תלוי מיקום משופר", "5.5", None, None),
    7: ("Enhanced location dependent addressing", "ניתוב תלוי מיקום משופר", "5.5", None, None),
    8: ("Enhanced location dependent addressing", "ניתוב תלוי מיקום משופר", "5.5", None, None),
    9: ("Enhanced presentation of a functional number", "הצגה מורחבת של מספר פונקציונלי", "5.3", range(1, 33), _Element.enhanced),
    10: ("Plain text", "טקסט חופשי", "5.4", range(1, 33), _Element.text),
    11: ("Alarm of the driver safety device", "אזעקת התקן ערנות הנהג", "5.6", (4,),
         lambda self, out, n: self.digits(out, "Engine number", 8, "Engine number", "מספר הקטר", "5.6")),
    12: ("Request to alert a controller", "בקשה להתריע לבקר", "5.7", (4,),
         lambda self, out, n: self.digits(out, "Group call reference", 8, "Service area and group ID", "אזור השירות ומזהה הקבוצה", "5.7")),
}  # fmt: skip


def decode(data: bytes, sender: str = MOBILE) -> DecodeResult:
    """Decode one element. Tag 2 has another layout if a collecting network device sent it, so the sender is an input."""
    if sender not in (MOBILE, NETWORK):
        raise ValueError(f"sender must be {MOBILE!r} or {NETWORK!r}")
    return _Element(bytes(data), sender).run()


def expand_initiator(octets: bytes) -> str:
    """The 12 digits that the network makes of the compressed number in five octets [TS-102610, 6.2 and 6.3]."""
    number = int.from_bytes(octets, "big")
    if len(octets) != 5 or number > 999_999_999_999:
        raise ValueError("five octets with a number of at most 12 digits are needed")
    return f"{number:012d}"


def encode_functional_number(digits: str, element: int) -> bytes:
    """Make a laboratory fixture with tag 5."""
    if not (digits.isascii() and digits.isdecimal() or digits == ""):
        raise ValueError("digits only")
    d = digits + "F" * (len(digits) % 2)
    number = bytes(int(d[i + 1] + d[i], 16) for i in range(0, len(d), 2))
    return bytes([element, 3 + len(number), 0, 5, len(number)]) + number
