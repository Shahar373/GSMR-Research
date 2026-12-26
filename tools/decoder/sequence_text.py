"""Read the message tables of SUBSET-076-6-3 test sequences from their documents.

Edition 4.0.0 is published as PDF, edition 2.3.3 as Word files next to databases that are protected. Both print every
message as a table with the columns Variable, Length, Value, Comment. Nothing here knows the packets or variables of ETCS.
"""

from __future__ import annotations

import io
import re
import subprocess
import tempfile
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from xml.etree import ElementTree

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
STEP = re.compile(r"^\s*Step\s+(\d+)\s*:\s*(.*?)\s*$")
HEAD = re.compile(r"^\s*Variable\s+Length\s+Value")
PAGE = re.compile(r"ERA \* EAL|Page \d+\s*/\s*\d+")
ROW = re.compile(r"^\s*([A-Z]+(?:_[A-Z0-9]+)+(?:\[ATO\])?)\s+(\d+)(?:\s(.*))?$")
VALUE = re.compile(r"^\s*(.*?)(?:\s{2,}.*)?$")
UNIT = re.compile(r"\((RBC|RIU)\D+(\d+)\)")


@dataclass
class Message:
    step: int
    title: str
    kind: str = ""  # BALISE, LOOP or RADIO; empty for anything else
    unit: str = ""  # the RBC or RIU of a radio message
    rows: list[list] = field(default_factory=list)  # name, bits, value as printed


def docx_text(data: bytes) -> str:
    """Tables of a Word document as lines with fixed columns, without passages marked as deleted."""

    def words(e) -> str:
        return "" if e.tag == W + "del" else (e.text or "") if e.tag == W + "t" else "".join(map(words, e)) + " " * (e.tag in (W + "p", W + "br"))

    with zipfile.ZipFile(io.BytesIO(data)) as z:
        body = ElementTree.fromstring(z.read("word/document.xml"))
    out = []
    for row in body.iter(W + "tr"):
        cells = [re.sub(r"\s+", " ", words(c)).strip() for c in row.findall(W + "tc")]
        if cells[0].startswith("Step "):  # title and remarks share one cell
            out.append(re.split(r" (?=Distance\b|Delay\b|Conditional\b)", cells[0])[0])
        elif len(cells) >= 3:
            out.append(f"{cells[0]:<50}  {cells[1]:<14}  {cells[2]:<70}  {'  '.join(cells[3:])}")
    return "\n".join(out)


def text_of(data: bytes, suffix: str) -> str:
    """Table text of a PDF or Word file. pdftotext and LibreOffice do the work."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder, "in" + suffix)
        path.write_bytes(data)
        if suffix == ".pdf":
            return subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, check=True).stdout.decode("utf-8", "replace")
        subprocess.run(["soffice", f"-env:UserInstallation=file://{folder}/profile", "--headless", "--convert-to", "docx", "--outdir", folder, path],
                       capture_output=True, check=True)  # fmt: skip
        return docx_text(path.with_suffix(".docx").read_bytes())


def _kind(title: str) -> str:
    return "BALISE" if title.startswith("Balise Group") else "LOOP" if title.startswith("Loop") else "RADIO" if title.startswith("Message") else ""


def messages(text: str) -> list[Message]:
    out: list[Message] = []
    current, table = None, False
    broken = False  # a page ended since the last step title, so the next equal title goes on with the same message
    column = width = 0
    for line in text.replace("\f", "\n").split("\n"):
        line = line.rstrip()
        if not line.strip():
            continue
        if PAGE.search(line):
            broken, table = True, False
            continue
        if m := STEP.match(line):
            step, title = int(m[1]), re.sub(r"\s+", " ", m[2])
            if not (broken and current and (current.step, current.title) == (step, title)):
                unit = UNIT.search(title)
                current = Message(step, title, _kind(title), f"{unit[1]} {unit[2]}" if unit else "")
                out.append(current)
            broken = table = False
            continue
        if m := HEAD.match(line):
            table = True
            column = line.index("Value")
            comment = line.find("Comment")
            width = (comment if comment > 0 else len(line)) - column
            continue
        if not table or current is None:
            continue
        if m := ROW.match(line):
            if m[1] in ("Q_UPDOWN", "NID_MESSAGE") and current.rows:  # a second message under the same title
                current = Message(current.step, current.title, current.kind, current.unit)
                out.append(current)
            rest = m[3] or ""
            if m[1] == "X_TEXT":  # the base "a" follows the character, which may be a space
                value = re.match(r"\s*(\S?)\s?(a)?(?:\s{2,}.*)?$", rest)
                char = value and (" " if value[1] == "a" and not value[2] else value[1])
                current.rows.append([m[1], int(m[2]), char if char else rest])
            else:
                current.rows.append([m[1], int(m[2]), VALUE.match(rest)[1].strip()])
        elif current.rows and len(current.rows[-1][0]) > 20 and re.fullmatch(r"\s*[A-Z]+", line[:column]) and not line[column:].strip():
            current.rows[-1][0] += line.strip()  # a long name is printed on two lines
        elif current.rows and (part := line[max(column - 2, 0) : column + width - 1].strip()) and re.fullmatch(r"[0-9A-Fa-f ]*[bdh]?|t_train_\d+", part):
            row = current.rows[-1]
            if not re.search(r"\d\s*[bd]$|[0-9A-F]\s*h$", row[2]):  # a long value is printed on two lines
                row[2] = f"{row[2]} {part}".strip()
    return [m for m in out if m.rows]
