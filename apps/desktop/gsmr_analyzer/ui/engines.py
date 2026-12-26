"""Inspect independent packaged test vectors without attaching a radio source."""
from PySide6.QtWidgets import (QComboBox, QHBoxLayout, QLabel, QMainWindow,
                               QPushButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)
from .lang import tr


class EngineLab(QMainWindow):
    def __init__(self, open_lab):
        super().__init__()
        from railproto.voice import calls
        from railproto.fixtures import load_file
        from .laboratory import fixtures
        self.examples = {}
        for path in sorted(fixtures.glob("*.json")):
            for sample in load_file(path):
                if sample.expect.get("verdict") == "ACCEPTED":
                    self.examples.setdefault("ETCS · " + sample.kind, sample)
        self.resize(980, 660)
        body = QWidget()
        self.setCentralWidget(body)
        layout = QVBoxLayout(body)
        self.note = QLabel()
        self.note.setWordWrap(True)
        layout.addWidget(self.note)
        bar = QHBoxLayout()
        layout.addLayout(bar)
        self.choice = QComboBox()
        self.choice.addItems(["UUIE · EIRENE", "GSM Full Rate"] + list(calls.SCENARIOS) + list(self.examples) + ["DEMO-TLV", "libgsm · PCM"])
        bar.addWidget(self.choice, 1)
        for key, title in (("etcs", "ETCS"), ("rf", "RF"), ("s2", "DSP")):
            btn = QPushButton(title)
            btn.clicked.connect(lambda checked=False, k=key: open_lab(k))
            bar.addWidget(btn)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        self.tree = QTreeWidget()
        self.tree.setRootIsDecorated(False)
        self.tree.setUniformRowHeights(True)
        layout.addWidget(self.tree)
        self.choice.currentIndexChanged.connect(self.render)
        tr.changed.connect(self.render)
        self.render()

    def render(self):
        from railproto.voice import calls, codec, numbering, uuie
        he = tr.rtl
        self.setWindowTitle("מנועי בדיקה GSM-R" if he else "GSM-R test engines")
        self.note.setText("דוגמאות מעבדה בלבד. מדידת RF, תרחישי שיחה והודעות ETCS הם מקורות נפרדים."
                          if he else "Lab examples only. RF measurements, call scenarios and ETCS examples have independent sources.")
        self.tree.clear()
        self.tree.setHeaderLabels(["שדה / זמן", "ערך", "משמעות", "מקור"] if he else
                                  ["Field / time", "Value", "Interpretation", "Reference"])
        def add(*values):
            self.tree.addTopLevelItem(QTreeWidgetItem([str(v) for v in values]))
        i = self.choice.currentIndex()
        if i == 0:
            # Same functional number example as tests/decoder/test_uuie.py.
            raw = bytes.fromhex("7E 09 00 05 06 30 23 21 43 05 F1")
            result = uuie.decode(raw)
            self.summary.setText(f"{result.verdict}   ·   {raw.hex(' ').upper()}")
            for f in result.leaves():
                add(f.name, f.value if f.name == "Functional number" else f.display, f"{f.bit_offset} + {f.bit_length} bits", f.clause)
                if f.name == "Functional number":
                    for part in numbering.parse(f.value, True).parts:
                        add(part.name, part.digits, part.meaning, part.clause)
        elif i == 1:
            frame = codec.pack(codec.DECODER_HOMING)
            params = codec.unpack(frame)
            self.summary.setText("בדיקת אריזה בלבד של מסגרת איפוס. אין פענוח שמע." if he else
                                 "Homing frame packing check only. No speech synthesis or audio decoding.")
            add("TS 100 961", f"{len(frame)} bytes", "MATCH" if tuple(params) == codec.DECODER_HOMING else "CHANGED", "4.1")
            for n, (bits, value) in enumerate(zip(codec.PARAMETER_BITS, params, strict=True)):
                add(n+1, value, f"{bits} bits", "Table 1.1")
        elif self.choice.currentText() in self.examples:
            from railproto.fixtures import decode_fixture
            sample = self.examples[self.choice.currentText()]
            result = decode_fixture(sample)
            self.summary.setText(f"{sample.id} · {sample.origin} · {result.verdict}")
            for field in result.leaves():
                add(field.name, field.display, f"{field.bit_offset} + {field.bit_length} bits", field.clause)
        elif self.choice.currentText() == "DEMO-TLV":
            from ..core import wire
            from ..core.catalogue import CODES
            from ..core.parsers import PARSERS
            raw = wire.encode("DL", next(iter(CODES)), 1, 0, {})
            result = PARSERS["DEMO-TLV"].parse(raw)
            self.summary.setText("פורמט לימודי בדיוני" if he else "Fictional teaching format")
            for field in result.walk():
                add(field.key, field.value, f"{field.offset} + {field.length} bytes", "DEMO-TLV")
        elif self.choice.currentText() == "libgsm · PCM":
            from railproto.voice import audio
            signal = audio.lab_speech("a-e")
            self.summary.setText("בדיקת שמע סינתטי מקומי" if he else "Local synthetic audio check")
            add("PCM", len(signal), "samples", "8 kHz")
            try:
                decoded = audio.through_full_rate(signal)
            except (codec.CodecUnavailable, AttributeError, OSError, ValueError):
                add("libgsm", "לא זמין" if he else "Unavailable", "—", "—")
            else:
                add("libgsm", len(decoded), "samples", "8 kHz")
                add("Segmental SNR", f"{audio.segmental_snr(signal, decoded):.2f} dB", "20 ms", "PCM")
        else:
            scenario = calls.SCENARIOS[self.choice.currentText()]
            self.summary.setText(scenario.title_he if he else scenario.title)
            for call in scenario.calls:
                number = numbering.parse(call.number)
                add(call.id, call.number, number.kind, f"Priority {call.priority}")
            for event in scenario.changes:
                add(f"{event.t_ms} ms", event.call, f"{event.party} · {event.state}", event.note)
        for n in range(3):
            self.tree.resizeColumnToContents(n)
