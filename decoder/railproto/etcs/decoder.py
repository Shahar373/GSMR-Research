"""Decoder for ETCS telegrams and messages, from bytes to a protocol tree.

``decode`` never raises for bad data: problems become issues, and every bit of the input is covered by exactly one leaf
of the tree. The input is plaintext of the application layer. The transport below it (balise coding, EuroRadio safety
layer, GSM-R) is not handled here, so a good result says nothing about how the bytes were received.
"""

from __future__ import annotations

from ..bits import BitReader, OutOfBits
from ..model import DecodeResult, Field, Issue, Severity
from .languages import V400, VERSIONS, for_version, language
from .schema import (BALISE, BALISE_HEADER, LOOP, LOOP_HEADER, OPAQUE, REPEATABLE, TEXT, TO_TRACK, TO_TRAIN, MessageDef, PacketDef,
                     Repeat, When)  # fmt: skip
from .values import interpret, version_text

PROTOCOL = "ETCS"
RADIO = "RADIO"
CONTAINERS = (BALISE, LOOP, RADIO)
SUPPORTED = VERSIONS
MAX_OCTETS = 4096
ERROR, WARNING, INFO = Severity.ERROR, Severity.WARNING, Severity.INFO


class _Stop(Exception):
    """The rest of the container cannot be interpreted."""


class _Decoder:
    def __init__(self, data: bytes, bit_length: int | None, container: str):
        self.r = BitReader(data, bit_length)
        self.data, self.container = data, container
        self.root: list[Field] = []
        self.issues: list[Issue] = []
        self.unsupported = False
        self.version = ""
        self.newer = False  # same X, higher Y than the documents define
        self.language, self.spec = language("3.0"), V400  # replaced as soon as the version is known
        self.title = {BALISE: "Balise telegram", LOOP: "Loop message", RADIO: "Radio message"}[container]
        self.seen: list[tuple[PacketDef, int | None, Field]] = []

    # ---- helpers
    def clause(self, number: str) -> str:
        """The clause with its document. Definitions that come from another document name it themselves."""
        return number if not number or "," in number else f"{self.spec}, {number}"

    def issue(self, code, severity, start, length, detail="", clause=""):
        self.issues.append(Issue(code, severity, start, length, detail, self.clause(clause)))

    def rest(self, out: list[Field], kind: str, label: str, label_he: str) -> None:
        """Cover the unread bits up to the current limit with one leaf."""
        if self.r.left:
            name = {"opaque": "(undefined content)", "unparsed": "(not parsed)", "padding": "(padding)", "filler": "(after end)"}[kind]
            out.append(Field(name, kind, self.r.pos, self.r.left, valid=kind != "unparsed", label=label, label_he=label_he))
            self.r.pos = self.r.end

    def unparsed(self, out: list[Field]) -> None:
        self.rest(out, "unparsed", "Could not be interpreted, see the issues", "לא ניתן לפענוח, ראו את רשימת הבעיות")

    def group(self, out, name, kind, label="", label_he="", clause="", index=()) -> Field:
        f = Field(name, kind, self.r.pos, 0, label=label, label_he=label_he, clause=clause, index=index)
        out.append(f)
        return f

    # ---- variables and bodies
    def variable(self, name: str, env: dict[str, int], out: list[Field], index=()) -> int:
        v = self.language.variables[name]
        start = self.r.pos
        raw = self.r.read(v.bits)
        env[name] = raw
        value, unit, text, valid = interpret(v, raw, env.get("Q_SCALE"))
        out.append(Field(name, "variable", start, v.bits, raw, value, unit, text, valid, self.clause(v.clause), index, v.en, v.he))
        if not valid:
            self.issue("INVALID_VALUE", ERROR, start, v.bits, f"{name} = {raw}: {text or 'digit outside 0-9'}", v.clause)
        return raw

    def body(self, items: tuple, env: dict[str, int], out: list[Field], index=()) -> None:
        for item in items:
            if isinstance(item, str):
                self.variable(item, env, out, index)
            elif isinstance(item, When):
                if env[item.name] in item.values:
                    self.body(item.body, env, out, index)
            elif isinstance(item, Repeat):
                count = self.variable("N_ITER", env, out, index)
                for k in range(1, count + 1):
                    g = self.group(out, f"[{k}]", "iteration", f"Data set {k} of {count}", f"מערכת נתונים {k} מתוך {count}",
                                   index=(*index, k))  # fmt: skip
                    try:
                        self.body(item.body, dict(env), g.children, (*index, k))
                    finally:
                        g.bit_length = self.r.pos - g.bit_offset
                        if not g.children:  # the data ended before the first variable
                            out.pop()
            elif item is TEXT:
                count = env["L_TEXT"]
                if count:
                    v = self.language.variables["X_TEXT"]
                    g = self.group(out, "X_TEXT", "text", v.en, v.he, self.clause(v.clause), index)
                    try:
                        for k in range(1, count + 1):
                            self.variable("X_TEXT", env, g.children, (*index, k))
                    finally:
                        g.bit_length = self.r.pos - g.bit_offset
                        g.value = "".join(chr(c.raw) for c in g.children)
                        if not g.children:
                            out.pop()
            elif item is OPAQUE:
                if self.r.left:
                    self.issue("UNDEFINED_CONTENT", INFO, self.r.pos, self.r.left, "defined by the application named in NID_XUSER")
                    self.rest(out, "opaque", "Content of an application outside ETCS, unsupported", "תוכן של יישום שמחוץ ל-ETCS, לא נתמך")

    # ---- packets
    def packet(self, direction: str, out: list[Field]) -> int:
        """Decode one packet and return its number. Raises _Stop if the position of the next one is unknown."""
        r, start = self.r, self.r.pos
        number = r.peek(8)
        d = self.language.packets(direction).get(number)
        name = f"Packet {number}"
        if d is None:
            g = self.group(out, name, "packet", "Unknown packet, unsupported", "חבילה לא מוכרת, לא נתמכת", self.clause("7.3.3.2"))
            header = ("NID_PACKET", "Q_DIR", "L_PACKET") if direction == TO_TRAIN else ("NID_PACKET", "L_PACKET")
        else:
            g = self.group(out, name, "packet", d.en, d.he, self.clause(d.clause))
            header = d.header
        env: dict[str, int] = {}
        limit = r.end
        try:
            if d is None and number == 0 and direction == TO_TRAIN:
                # Packet 0 has neither Q_DIR nor L_PACKET where it exists (X >= 2), so its end is not known here.
                self.variable("NID_PACKET", env, g.children)
                self.issue("UNKNOWN_PACKET", ERROR, start, 8, f"packet 0 is not defined for version {self.version} and has no length", "6.5.1.5.3")
                raise _Stop
            try:
                for var in header:
                    self.variable(var, env, g.children)
            except OutOfBits:
                self.issue("TRUNCATED", ERROR, r.pos, r.left, f"the data ends inside the header of packet {number}")
                raise _Stop from None
            if "L_PACKET" not in env:
                self.plain_body(d, env, g)
                return number
            used = r.pos - start
            length = env["L_PACKET"]
            if length < used:
                self.issue("PACKET_LENGTH", ERROR, r.pos - 13, 13, f"L_PACKET {length} is shorter than the header, {used} bits", "7.5.1.49")
                raise _Stop
            cut = start + length > limit
            if cut:
                self.issue("TRUNCATED", ERROR, limit, 0, f"packet {number} has {length} bits, only {limit - start} are present", "7.5.1.49")
            r.end = min(limit, start + length)
            if d is None:
                known = "higher system version, to be ignored" if self.newer else "not defined, counts as an invalid value"
                self.issue("UNKNOWN_PACKET", INFO if self.newer else ERROR, start, 8, f"packet {number}: {known}",
                           "3.17.3.11" if self.newer else "7.3.3.4")  # fmt: skip
                self.rest(g.children, "opaque", "Content without a definition, unsupported", "תוכן ללא הגדרה, לא נתמך")
            else:
                try:
                    self.body(d.body, env, g.children)
                    if r.left:
                        self.issue("PACKET_LENGTH", ERROR, r.pos, r.left, f"packet {number} ends {r.left} bits before L_PACKET", "7.5.1.49")
                except OutOfBits as e:
                    if not cut:
                        self.issue("PACKET_LENGTH", ERROR, e.position, r.left, f"packet {number} needs more bits than L_PACKET {length}",
                                   "7.5.1.49")  # fmt: skip
            self.unparsed(g.children)
            if cut:
                raise _Stop
            return number
        finally:
            r.end = limit
            g.bit_length = r.pos - start
            if d is not None and g.children:
                self.seen.append((d, env.get("Q_DIR"), g))

    def plain_body(self, d: PacketDef, env, g: Field) -> None:
        try:
            self.body(d.body, env, g.children)
        except OutOfBits:
            self.issue("TRUNCATED", ERROR, self.r.pos, self.r.left, f"the data ends inside packet {d.number}")
            raise _Stop from None

    # ---- containers
    def check_packets(self, direction: str, media: set[str]) -> None:
        first: dict[tuple[int, int | None], int] = {}
        repeatable = self.language.repeatable if direction == TO_TRAIN else REPEATABLE[TO_TRACK]
        for d, q_dir, g in self.seen:
            if not media & set(d.media):
                self.issue("PACKET_MEDIUM", WARNING, g.bit_offset, 8, f"packet {d.number} is not defined for {'/'.join(sorted(media))}", d.clause)
            since = self.language.since.get(d.number, "") if direction == TO_TRAIN else ""
            if since > self.version:
                self.issue("PACKET_VERSION", WARNING, g.bit_offset, 8, f"packet {d.number} needs system version {since}", "6.5.1.7")
            if d.number in repeatable:
                continue
            for other in ((q_dir,) if q_dir in (None, 3) else (q_dir, 2) if q_dir != 2 else (0, 1, 2)):
                if (d.number, other) in first:
                    self.issue("PACKET_REPEATED", ERROR, g.bit_offset, 8, f"packet {d.number} occurs more than once for a direction",
                               "8.4.1.4" if direction == TO_TRAIN else "8.4.1.5")  # fmt: skip
                    break
            first[d.number, q_dir] = g.bit_offset

    def check_version(self, raw: int, start: int) -> bool:
        """Decide what may be decoded. The version comes before every other check [3.17.3.3]."""
        self.version = version_text(raw)
        found = for_version(self.version)
        if found:
            self.language, self.spec = found, found.spec
            self.newer = self.version != found.version
            if self.newer:
                self.issue("VERSION_NEWER", WARNING, start, 7, f"{self.version} is newer than SRS 4.0.0; known packets follow the "
                           f"{found.version} definitions", "3.17.3.11")  # fmt: skip
            return True
        self.unsupported = True
        x = raw >> 4
        if x in (1, 2):
            why, clause = "SRS 4.0.0 lists it as not valid and no document defines its content", "7.5.1.79"
        else:
            why, clause = "information of such systems is to be ignored" if not x else "no published document defines it", "3.17.3.5"
        self.issue("VERSION_UNSUPPORTED", ERROR, start, 7, f"system version {self.version}: {why}", clause)
        return False

    def telegram(self) -> None:
        r = self.r
        names, clause = (BALISE_HEADER, "8.4.2.1") if self.container == BALISE else (LOOP_HEADER, "8.4.3.1")
        head = self.group(self.root, "Header", "header", "Telegram header", "כותרת הטלגרמה", self.clause(clause))
        env: dict[str, int] = {}
        try:
            for name in names:
                self.variable(name, env, head.children)
                if name == "M_VERSION" and not self.check_version(env[name], r.pos - 7):
                    head.bit_length = r.pos
                    self.rest(self.root, "opaque", "Not decoded: unsupported system version", "לא פוענח: גרסת מערכת לא נתמכת")
                    return
        except OutOfBits:
            self.issue("TRUNCATED", ERROR, r.pos, r.left, "the data ends inside the header", clause)
            raise _Stop from None
        finally:
            head.bit_length = head.bit_length or r.pos  # already set if the version is unsupported
        if env["Q_UPDOWN"] != 1:
            self.issue("DIRECTION", ERROR, 0, 1, "no content is defined for down link telegrams", clause)
        if env["Q_MEDIA"] != (self.container == LOOP):
            self.issue("MEDIUM", ERROR, 8, 1, f"Q_MEDIA does not match a {self.container.lower()}", clause)
        if self.container == BALISE:
            self.title = f"Balise telegram, group {env['NID_C']}-{env['NID_BG']}, balise {env['N_PIG'] + 1} of {env['N_TOTAL'] + 1}"
            if env["N_PIG"] > env["N_TOTAL"]:
                self.issue("GROUP_POSITION", WARNING, 9, 6, "N_PIG is beyond the end of the group", "7.5.1.81")
        else:
            self.title = f"Loop message, loop {env['NID_C']}-{env['NID_LOOP']}"
        count = 0
        while r.left >= 8:
            count += 1
            number = self.packet(TO_TRAIN, self.root)
            if number == self.language.first and count > 1 and self.container == BALISE:
                self.issue("PACKET_ORDER", WARNING, self.root[-1].bit_offset, 8, f"packet {number} must be the first packet",
                           "6.5.1.6.4" if number else "8.4.2.3")  # fmt: skip
            if number == 255:
                self.rest(self.root, "filler", "After the end of information, not evaluated", "אחרי סוף המידע, לא נבדק")
                break
        else:
            self.issue("END_MISSING", ERROR, r.pos, r.left, "no packet 255", clause)
            self.unparsed(self.root)
        self.check_packets(TO_TRAIN, {self.container})

    def radio(self, system_version: str) -> None:
        r = self.r
        x, _, y = system_version.partition(".")
        if not self.check_version(int(x) << 4 | int(y), 0):
            self.issues[-1] = Issue("VERSION_UNSUPPORTED", ERROR, 0, 0, self.issues[-1].detail, self.issues[-1].clause)
            self.rest(self.root, "opaque", "Not decoded: unsupported system version", "לא פוענח: גרסת מערכת לא נתמכת")
            return
        head = self.group(self.root, "Header", "header", "Message header", "כותרת ההודעה", self.clause("8.4.4"))
        env: dict[str, int] = {}
        d = self.language.messages.get(r.peek(8)) if r.left >= 8 else None
        try:
            for name in d.header if d else ("NID_MESSAGE", "L_MESSAGE"):
                self.variable(name, env, head.children)
                if name == "L_MESSAGE":
                    declared = env[name] * 8
                    if declared != r.length:
                        self.issue("MESSAGE_LENGTH", ERROR, 8, 10, f"L_MESSAGE gives {env[name]} octets, the data has {r.length / 8:g}; "
                                   "the entire message is to be rejected", "8.4.4.2.1")  # fmt: skip
                        if declared >= r.pos:
                            r.end = min(r.end, declared)
            head.bit_length = r.pos
            if d is None:
                self.unsupported = True
                self.title = f"Message {env['NID_MESSAGE']}: unknown"
                self.issue("UNKNOWN_MESSAGE", INFO if self.newer else ERROR, 0, 8, f"message {env['NID_MESSAGE']} is not defined",
                           "3.17.3.11" if self.newer else "8.4.4.1.1")  # fmt: skip
                self.rest(self.root, "opaque", "Content without a definition, unsupported", "תוכן ללא הגדרה, לא נתמך")
                return
            self.title = f"Message {d.number}: {d.en}"
            if d.body:
                g = self.group(self.root, "Variables", "header", "Variables of this message", "משתני ההודעה", self.clause(d.clause))
                try:
                    self.body(d.body, env, g.children)
                finally:
                    g.bit_length = r.pos - g.bit_offset
        except OutOfBits:
            self.issue("TRUNCATED", ERROR, r.pos, r.left, "the data ends inside the fixed part of the message", d.clause if d else "8.4.4")
            raise _Stop from None
        finally:
            head.bit_length = head.bit_length or r.pos
        if d.number == 39 and env["M_ACK"]:
            self.issue("ACK_NOT_ALLOWED", WARNING, 50, 1, "M_ACK of message 39 must be 0", "8.4.4.6.3")
        while r.left >= 8:
            self.packet(d.direction, self.root)
        self.rest(self.root, "padding", "Padding to a full octet", "ריפוד לאוקטט שלם")  # 8.4.4.5
        self.check_message(d)

    def check_message(self, d: MessageDef) -> None:
        numbers = {p.number for p, _, _ in self.seen}
        for choice in d.required:
            if not numbers & set(choice):
                self.issue("PACKET_MISSING", ERROR, 0, 8, f"message {d.number} needs packet {' or '.join(map(str, choice))}", d.clause)
        allowed = {n for c in d.required for n in c} | set(d.optional)
        for p, _, g in self.seen:
            if p.number not in allowed:
                self.issue("PACKET_NOT_LISTED", WARNING, g.bit_offset, 8, f"packet {p.number} is not listed for message {d.number}", "8.4.4.4")
        self.check_packets(d.direction, set(d.media))

    def run(self, system_version: str) -> DecodeResult:
        try:
            if self.container == RADIO:
                self.radio(system_version)
            else:
                self.telegram()
        except _Stop:
            pass
        self.r.end = self.r.length
        self.unparsed(self.root)
        self.issues.sort(key=lambda i: (i.bit_offset, i.code))
        return DecodeResult(PROTOCOL, self.container, self.title, self.spec, self.version, self.data, self.r.length,
                            [f for f in self.root if f.bit_length], self.issues, self.unsupported)  # fmt: skip


def decode(data: bytes, container: str, *, bit_length: int | None = None, system_version: str = "2.1") -> DecodeResult:
    """Decode plaintext application data.

    ``container`` says where the bytes come from, because the data itself does not. ``bit_length`` is needed when the last
    octet is not full. ``system_version`` applies to radio messages only: they do not carry the version, it is agreed when
    the session is set up. Telegrams and loop messages state their own.
    """
    if container not in CONTAINERS:
        raise ValueError(f"container must be one of {CONTAINERS}")
    x, dot, y = system_version.partition(".")
    if not (dot and x.isdecimal() and y.isdecimal() and int(x) < 8 and int(y) < 16):
        raise ValueError(f"system_version must look like 2.1, not {system_version!r}")
    data = bytes(data)
    if len(data) > MAX_OCTETS:
        n = len(data) * 8
        whole = Field("(not parsed)", "unparsed", 0, n, valid=False, label="Input is too long", label_he="הקלט ארוך מדי")
        issue = Issue("INPUT_TOO_LONG", ERROR, 0, n, f"{len(data)} octets, the limit of this program is {MAX_OCTETS}")
        return DecodeResult(PROTOCOL, container, "Input too long", V400, "", data, n, [whole], [issue], True)
    return _Decoder(data, bit_length, container).run(system_version)


def decode_balise(data: bytes, bit_length: int | None = None) -> DecodeResult:
    return decode(data, BALISE, bit_length=bit_length)


def decode_loop(data: bytes, bit_length: int | None = None) -> DecodeResult:
    return decode(data, LOOP, bit_length=bit_length)


def decode_radio(data: bytes, system_version: str = "2.1") -> DecodeResult:
    return decode(data, RADIO, system_version=system_version)
