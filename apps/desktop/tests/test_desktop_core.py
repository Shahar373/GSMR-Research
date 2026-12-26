"""Engine, wire format, export, languages and the rules that the application must keep."""

import ast
import csv
import hashlib
import json
import re
import string
import subprocess
import sys
from pathlib import Path

import pytest

from gsmr_analyzer import i18n
from gsmr_analyzer.sources.base import Link, Mode, Origin
from gsmr_analyzer.core import wire
from gsmr_analyzer.core.catalogue import CODES, LAYERS, MESSAGES, STATUSES
from gsmr_analyzer.core.engine import Simulation
from gsmr_analyzer.core.events import Event, format_time, parse_time
from gsmr_analyzer.core.export import export_csv, export_json
from gsmr_analyzer.core.radio import ADAPTERS, IllustrativeRadio
from gsmr_analyzer.core.scenarios import SCENARIOS, LabParams
from gsmr_analyzer.core.stats import compare, stats_of

APP = Path(__file__).resolve().parents[1]
PACKAGE = APP / "gsmr_analyzer"


def digest(events):
    h = hashlib.sha256()
    for e in events:
        h.update(repr((e.no, e.t_ms, e.msg, e.endpoint, e.status, e.channel, e.level_db, e.txn)).encode() + e.raw)
    return h.hexdigest()[:16]


# ---- scenarios
def test_the_eight_scenarios_exist():
    assert set(SCENARIOS) == {"NORMAL", "HIGH_ACTIVITY", "WEAK_SIGNAL", "COVERAGE_LOSS", "RECOVERY", "VALIDATION_ERRORS",
                              "MOBILITY", "MIXED_UL_DL"}  # fmt: skip


@pytest.mark.parametrize("key", SCENARIOS)
def test_scenario_is_reproducible_in_any_step_size(key):
    whole = Simulation(SCENARIOS[key]).advance_to(60_000)
    sim, parts, t = Simulation(SCENARIOS[key]), [], 0
    while t < 60_000:
        t = min(t + 37.5, 60_000)
        parts += sim.advance_to(t)
    assert whole and digest(whole) == digest(parts)
    assert digest(Simulation(SCENARIOS[key], 7).advance_to(60_000)) != digest(whole)


@pytest.mark.parametrize("key", SCENARIOS)
def test_scenario_events_are_valid_and_look_synthetic(key):
    events = Simulation(SCENARIOS[key]).advance_to(120_000)
    assert [e.no for e in events] == list(range(1, len(events) + 1))
    assert all(a.t_ms <= b.t_ms for a, b in zip(events, events[1:]))
    for e in events:
        e.check()
        assert e.uid.startswith("SYN-") and e.name.startswith("DEMO_")
        assert e.endpoint.startswith(("SIM-", "DEMO-")), e
        if key != "VALIDATION_ERRORS":
            assert not e.decoded().issues


def test_scenarios_show_what_their_names_say():
    def of(key, end=120_000):
        return Simulation(SCENARIOS[key]).advance_to(end)

    normal = stats_of(of("NORMAL"))
    assert stats_of(of("HIGH_ACTIVITY")).total > 5 * normal.total
    assert stats_of(of("WEAK_SIGNAL")).problem_share > 3 * normal.problem_share
    assert stats_of(of("MOBILITY")).message["CELL_CHANGE_DONE"] > normal.message["CELL_CHANGE_DONE"]
    outage = of("COVERAGE_LOSS", 44_000)
    assert {e.msg for e in outage if 12_000 <= e.t_ms < 22_000} >= {"LINK_LOST"}
    assert any(e.msg == "LINK_RESTORED" and e.t_ms >= 22_000 for e in outage)
    assert any(e.msg == "LINK_RESTORED" for e in of("RECOVERY"))
    assert {"ERROR", "WARNING"} <= {e.status for e in of("VALIDATION_ERRORS")}
    mixed = stats_of(of("MIXED_UL_DL")).direction
    assert 0.4 < mixed["UL"] / (mixed["UL"] + mixed["DL"]) < 0.75


def test_controls_change_the_result_and_reject_nonsense():
    base = Simulation(SCENARIOS["NORMAL"]).advance_to(60_000)
    weak = Simulation(SCENARIOS["NORMAL"], params=LabParams(strength_db=-38)).advance_to(60_000)
    assert stats_of(weak).problem_share > stats_of(base).problem_share
    for bad in ({"noise_db": 5}, {"speed_kmh": -1}, {"mobility": "FLY"}, {"fading_db": float("nan")}):
        with pytest.raises(ValueError):
            LabParams(**bad)


def test_spectrum_depends_only_on_seed_parameters_and_time():
    import numpy as np

    scenario = SCENARIOS["NORMAL"]
    a, b = IllustrativeRadio(scenario, 5), IllustrativeRadio(scenario, 5)
    b.frame(100, [])  # an extra picture must not disturb later ones
    activity = [(8, -30.0, 10.0)]
    assert np.array_equal(a.frame(5000, activity).power_db, b.frame(5000, activity).power_db)
    assert not np.array_equal(a.frame(5000, activity).power_db, a.frame(5050, activity).power_db)
    assert np.isfinite(a.frame(5000, activity).power_db).all()


def test_no_adapter_claims_calibration():
    for adapter in ADAPTERS.values():
        assert adapter.info.calibrated is False
        assert "sim" in adapter.info.unit and "dBm" not in adapter.info.unit


# ---- wire format
def test_frames_round_trip():
    raw = wire.encode("UL", 0x101, 7, 1234, {"endpoint": "SIM-TRAIN-01", "level": -41.5, "attempt": 2})
    decoded = wire.decode(raw)
    values = {f.key: f.value for f in decoded.walk()}
    assert not decoded.issues
    assert (values["endpoint"], values["level"], values["attempt"]) == ("SIM-TRAIN-01", "-41.5", "2")


def test_every_byte_belongs_to_a_field(make_events):
    for e in make_events(300, "MIXED_UL_DL"):
        decoded = e.decoded()
        assert all(decoded.field_at(i) for i in range(len(e.raw)))
        for f in decoded.walk():
            for child in f.children:
                assert f.offset <= child.offset and child.end <= f.end


def test_decoder_reports_damage_and_never_raises(make_events):
    import random

    rng = random.Random(1)
    raw = make_events(1)[0].raw
    assert {i.code for i in wire.decode(raw[:10]).issues} == {"TRUNCATED"}
    assert "FRAME_TOO_LONG" in {i.code for i in wire.decode(bytes(5000)).issues}
    assert wire.decode(b"").issues
    for _ in range(3000):
        data = bytearray(rng.choice((raw, rng.randbytes(rng.randrange(60)))))
        for _ in range(rng.randrange(1, 5)):
            if data:
                data[rng.randrange(len(data))] = rng.randrange(256)
        decoded = wire.decode(bytes(data[: rng.randrange(len(data) + 1)]), CODES)
        for issue in decoded.issues:
            assert f"issue.{issue.code}" in i18n.LANGUAGES["en"]
        for f in decoded.walk():
            assert f"field.{f.key}" in i18n.LANGUAGES["en"]


@pytest.mark.parametrize("bad", [{"channel": 0}, {"channel": 16}, {"result": "MAYBE"}, {"endpoint": ""}, {"endpoint": "x" * 25}])
def test_encoder_refuses_values_outside_the_format(bad):
    with pytest.raises(ValueError):
        wire.encode("UL", 1, 1, 1, bad)


# ---- time, statistics, comparison
def test_time_text():
    assert format_time(3_723_004) == "01:02:03.004"
    for t in (0, 1, 59_999, 3_723_004):
        assert parse_time(format_time(t)) == t
    assert parse_time("1:30") == 90_000 and parse_time("2.5") == 2_500
    for bad in ("", "a", "1:2:3:4", "-5", "nan", "inf"):
        with pytest.raises(ValueError):
            parse_time(bad)


def test_statistics_in_parts_equal_statistics_at_once(make_events):
    events = make_events(2000)
    whole, parts = stats_of(events), stats_of(events[:700])
    parts.add(events[700:])
    assert whole == parts
    assert whole.total == sum(whole.direction.values()) == sum(whole.per_second.values()) == 2000


def test_comparison(make_events):
    a, b = make_events(500, "NORMAL"), make_events(500, "NORMAL", 77)
    assert compare(a, make_events(500, "NORMAL")).identical
    assert compare(a, a[:400]).first_difference == 400
    result = compare(a, b)
    assert not result.identical and result.rows()
    assert compare([], []).identical


# ---- export
def test_csv_export(tmp_path, make_events):
    events = make_events(50, "NORMAL")
    path = tmp_path / "out.csv"
    marks = {events[0].no: (True, "=1+1"), events[1].no: (False, "הערה עם SIM-TRAIN-01, ומרכאות \"")}
    assert export_csv(path, events, lambda e: i18n.describe("he", e), marks) == 50
    assert path.read_bytes().startswith(b"\xef\xbb\xbf")
    rows = list(csv.DictReader(path.open(encoding="utf-8-sig", newline="")))
    assert len(rows) == 50 and {r["synthetic"] for r in rows} == {"TRUE"}
    assert rows[0]["note"] == "'=1+1" and rows[1]["note"] == marks[events[1].no][1]
    assert [bytes.fromhex(r["demo_frame_hex"]) for r in rows] == [e.raw for e in events]
    assert [int(r["time_ms"]) for r in rows] == [e.t_ms for e in events]


def test_json_export(tmp_path, make_events):
    events = make_events(50, "MIXED_UL_DL")
    path = tmp_path / "out.json"
    export_json(path, events, lambda e: i18n.describe("en", e), {events[3].no: (True, "שלום")}, {"seed": 1})
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["synthetic"] is True and data["notice"].startswith("SYNTHETIC")
    assert data["event_count"] == 50 and data["events"][3]["note"] == "שלום" and data["events"][3]["bookmark"] is True
    assert [e["event_id"] for e in data["events"]] == [e.uid for e in events]


def test_failed_export_leaves_the_old_file(tmp_path, make_events):
    path = tmp_path / "out.csv"
    path.write_text("old")

    def broken(_):
        raise RuntimeError

    with pytest.raises(RuntimeError):
        export_csv(path, make_events(5), broken)
    assert path.read_text() == "old" and [p.name for p in tmp_path.iterdir()] == ["out.csv"]


# ---- invalid data
def test_invalid_events_are_refused(make_events):
    good = make_events(1)[0]
    good.check()
    names = ("no", "t_ms", "direction", "layer", "category", "msg", "endpoint", "status", "channel", "level_db", "txn", "raw", "args")
    base = {n: getattr(good, n) for n in names}
    for change in ({"msg": "REAL"}, {"direction": "XX"}, {"layer": "L9"}, {"status": "?"}, {"t_ms": -1}, {"raw": "text"}, {"args": []}):
        with pytest.raises(ValueError):
            Event(**{**base, **change}).check()


# ---- languages
def placeholders(text):
    return sorted(name for _, name, _, _ in string.Formatter().parse(text) if name)


def test_languages_have_the_same_keys_and_placeholders():
    en, he = i18n.LANGUAGES["en"], i18n.LANGUAGES["he"]
    assert en.keys() == he.keys()
    for key in en:
        assert placeholders(en[key]) == placeholders(he[key]), key
        assert he[key].strip()
    assert sum(bool(re.search("[א-ת]", v)) for v in he.values()) > 0.9 * len(he)


def test_every_key_used_in_the_code_exists():
    known = i18n.LANGUAGES["en"].keys()
    for path in PACKAGE.rglob("*.py"):
        for key in re.findall(r"\btr\(\"([a-z_.]+)\"", path.read_text(encoding="utf-8")):
            assert key in known, f"{path.name}: {key}"
    for m in MESSAGES:
        assert {f"msg.{m}.d", f"msg.{m}.e", f"msg.{m}.p"} <= known
    reasons = {m for path in PACKAGE.rglob("*.py") for m in re.findall(r"Source(?:Lost|Unavailable|Ended)\(\"([A-Z_]+)\"", path.read_text("utf-8"))}
    assert len(reasons) >= 9 and {f"link.reason.{r}" for r in reasons | {"ERROR", "LAB_CHANGED"}} <= known
    assert {f"link.{k}" for k in Link} | {f"origin.{k}" for k in Origin} | {f"mode.{k}" for k in Mode} <= known
    assert {f"mode.{k}.d" for k in Mode} | {f"badge.{o}" for o in set(Origin) - {"IMPORTED"}} <= known
    assert {f"scenario.{s}" for s in SCENARIOS} | {f"status.{s}" for s in STATUSES} <= known
    assert LAYERS


def test_technical_values_are_isolated_in_hebrew_sentences(make_events):
    for e in make_events(800, "MIXED_UL_DL"):
        text = i18n.describe("he", e)
        assert text.count("\u2066") == text.count("\u2069")
        outside = re.sub("\u2066[^\u2069]*\u2069", "", text)
        assert not re.search(r"SIM-|DEMO-|\d", outside), text
        assert "\u2066" not in i18n.describe("en", e)


# ---- rules of the project
ALLOWED = {"PySide6", "pyqtgraph", "numpy", "gsmr_analyzer"}
FORBIDDEN_STDLIB = {"socket", "ssl", "http", "urllib", "ftplib", "smtplib", "asyncio", "socketserver", "serial", "xmlrpc", "webbrowser",
                    "subprocess", "multiprocessing", "pickle"}  # fmt: skip


def test_application_import_boundaries():
    for path in PACKAGE.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and not node.level:
                names = [node.module]
            else:
                continue
            for name in names:
                # Only the laboratory windows may reach the RF UI or the offline decoder.
                exceptions = {
                    "__main__.py": {"multiprocessing"},
                    "ui/laboratory.py": {"gsmr_rf.ui", "gsmr_rf.ui.app", "gsmr_rf.ui.lang",
                                         "gsmr_rf.ui.session", "railproto.fixtures", "railproto.inspector"},
                    "ui/fixture_run.py": {"railproto.records"},
                    "ui/engines.py": {"railproto.voice", "railproto.fixtures"},
                    "ui/main_window.py": {"gsmr_rf.ui.lang"},
                }
                if name in exceptions.get(path.relative_to(PACKAGE).as_posix(), set()):
                    continue
                top = name.split(".")[0]
                assert top in ALLOWED or top in sys.stdlib_module_names and top not in FORBIDDEN_STDLIB, f"{path.name}: {name}"
                assert not re.match(r"PySide6\.Qt(Network|Bluetooth|SerialPort|Positioning|WebSockets|Multimedia)", name), path.name


def test_core_and_storage_model_do_not_need_qt():
    code = ("import sys; import gsmr_analyzer.core.engine, gsmr_analyzer.core.export, gsmr_analyzer.core.stats, gsmr_analyzer.i18n,"
            " gsmr_analyzer.storage.store, gsmr_analyzer.sources.runner, gsmr_analyzer.sources.replay, gsmr_analyzer.sources.producer,"
            " gsmr_analyzer.sources.rf, gsmr_analyzer.sources.simulation; sys.exit(any(m.startswith('PySide6') for m in sys.modules))")  # fmt: skip
    assert subprocess.run([sys.executable, "-c", code], cwd=APP).returncode == 0


def test_reference_copy_is_current():
    out = subprocess.run([sys.executable, str(APP / "tools/sync_references.py"), "--check"], capture_output=True, text=True)
    assert out.returncode == 0, out.stdout + out.stderr


def test_messages_cite_only_known_statements():
    data = json.loads((PACKAGE / "data/references.json").read_text(encoding="utf-8"))
    for m in MESSAGES.values():
        assert set(m.refs) <= data["requirements"].keys() and set(m.questions) <= data["questions"].keys()
