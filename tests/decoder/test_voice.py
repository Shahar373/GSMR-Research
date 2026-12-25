import io
import json
import math
import re

import pytest

np = pytest.importorskip("numpy")

import capabilities  # noqa: E402
from railproto.model import Verdict  # noqa: E402
from railproto.voice import audio, calls, codec, numbering, report  # noqa: E402
from railproto.voice.calls import Call, Change, Scenario, Service, State  # noqa: E402

needs_libgsm = pytest.mark.skipif(not audio.full_rate_available(), reason="libgsm is not installed")


# ---- numbers: expected values worked out from the tables of EIRENE SRS 16.1.0


@pytest.mark.parametrize(
    ("digits", "kind", "values"),
    [
        ("21234501", "train function number", {"Train number": ("12345", ""), "Function code": ("01", "leading driver")}),
        ("20004210", "train function number", {"Train number": ("00042", ""), "Function code": ("10", "chief conductor")}),
        ("21234567840", "train function number", {"Train number": ("12345678", ""), "Function code": ("40", "ERTMS/ETCS")}),
        ("31234567801", "engine function number", {"Engine number": ("12345678", "")}),
        ("412345678960", "coach function number", {"Coach number": ("123456789", ""), "Function code": ("60", "recorded passenger information")}),
        ("5000001299", "group call", {"Service area": ("00001", "allocated nationally"), "Group ID": ("299", "railway emergency call, trains")}),
        ("5000001512", "group call", {"Group ID": ("512", "dedicated shunting group 12")}),
        ("5100001203", "broadcast call", {"Group ID": ("203", "public address in several trains")}),
        ("6123455012", "maintenance and shunting team", {"Team type": ("5", "shunting team"), "Team member": ("0", "shunting leader"), "Team number": ("12", "")}),
        ("71234501", "train controller", {"Location number": ("12345", "allocated nationally"), "Function code": ("01", "primary controller")}),
        ("8123456", "mobile subscriber number", {"Subscriber number": ("123456", "")}),
        ("1200", "short code", {"Short code": ("1200", "location dependent: primary controller")}),
        ("1612", "short code", {"Short code": ("1612", "confirmation of high priority and emergency calls")}),
        ("112", "short code", {"Short code": ("112", "European emergency number")}),
    ],
)
def test_numbers(digits, kind, values):
    n = numbering.parse(digits)
    assert n.valid and n.kind == kind
    assert "".join(p.digits for p in n.parts) == digits
    parts = {p.name: (p.digits, p.meaning) for p in n.parts}
    assert {k: parts[k] for k in values} == values


@pytest.mark.parametrize("digits", ["", "2", "2123", "212345678901", "2012345601", "3123401", "500000129", "50000012990", "0123", "55", "12a4", "٤٥", "1" * 20])
def test_wrong_numbers_are_reported(digits):
    assert numbering.parse(digits).problems


def test_reserved_codes_are_named_and_not_refused():
    n = numbering.parse("21234599")
    assert n.valid and n.parts[-1].meaning == "reserved"


def test_international_number_and_breakout_code():
    n = numbering.parse("90003321234501")
    assert [(p.name, p.start, p.digits) for p in n.parts] == [
        ("Breakout code", 0, "900"), ("International code", 3, "033"), ("Call type", 6, "2"), ("Train number", 7, "12345"), ("Function code", 12, "01")]  # fmt: skip
    assert numbering.parse("03321234501", international=True).valid


def test_cell_dependent_routing():
    table = {("lab cell 1", "1200"): "71000101", ("lab cell 2", "1200"): "71000201", ("lab cell 2", "1205"): "71000301"}
    assert numbering.route("1200", "lab cell 1", table) == "71000101"
    assert numbering.route("1200", "lab cell 2", table) == "71000201"
    assert numbering.route("1205", "lab cell 2", table) == "71000301"
    assert numbering.route("1205", "lab cell 1", table) == "71000101"
    assert numbering.route("1300", "lab cell 1", table) is None and numbering.route("1612", "lab cell 1", table) is None


# ---- presentation of functional numbers: octets written by hand from the figure in 11.5.5


def test_functional_number_from_octets():
    r = numbering.decode_functional_number(bytes.fromhex("7e 09 00 05 06 30 23 21 43 05 f1"))
    assert r.verdict == Verdict.ACCEPTED
    assert r.fields[-1].value == "03321234501"
    assert (r.fields[-1].bit_offset, r.fields[-1].bit_length) == (40, 48)
    assert [i.code for i in r.issues] == ["FILLER"]


def test_no_functional_number():
    r = numbering.decode_functional_number(bytes.fromhex("7e 03 00 05 00"))
    assert r.verdict == Verdict.ACCEPTED and [i.code for i in r.issues] == ["NO_NUMBER"]


@pytest.mark.parametrize(
    ("octets", "code"),
    [("7e", "TRUNCATED"), ("7e0900050630232143", "ELEMENT_LENGTH"), ("7e0900050630232143", "NUMBER_LENGTH"), ("7e04010501 21", "INVALID_VALUE"),
     ("7e04000601 21", "INVALID_VALUE"), ("7e04000501 1a", "INVALID_VALUE")],
)  # fmt: skip
def test_functional_number_errors(octets, code):
    data = bytes.fromhex(octets)
    r = numbering.decode_functional_number(data)
    assert r.verdict == Verdict.REJECTED and code in [i.code for i in r.issues]
    assert sum(f.bit_length for f in r.fields) == len(data) * 8


def test_functional_number_never_raises():
    rng = np.random.default_rng(3)
    for _ in range(3000):
        data = rng.integers(0, 256, rng.integers(0, 14), dtype=np.uint8).tobytes()
        if len(data) > 3 and rng.random() < 0.7:
            data = data[:1] + bytes([len(data) - 2, 0, 5]) + data[4:]
        r = numbering.decode_functional_number(data)
        json.dumps(r.to_dict())
        assert sum(f.bit_length for f in r.fields) == len(data) * 8


# ---- calls


def test_priorities():
    assert [[calls.may_preempt(a, b) for b in range(5)] for a in range(5)] == [[a < b for b in range(5)] for a in range(5)]
    assert [p.answered_automatically for p in calls.PRIORITIES.values()] == [True, None, True, True, False]
    with pytest.raises(ValueError):
        calls.may_preempt(5, 0)


def test_scenarios_are_consistent():
    for s in calls.SCENARIOS.values():
        assert s.check() == [] and s.synthetic
        assert all(numbering.parse(c.number).valid for c in s.calls)
        assert all(0 <= a < b <= s.end_ms for *_, a, b in s.segments())


def scenario(service, *changes, priorities=(3, 4)):
    return Scenario("t", "t", (Call("A", service, "1200", priorities[0]), Call("B", service, "1200", priorities[1])), tuple(Change(*c) for c in changes), 100)


def test_scenario_rules():
    S = State
    two = scenario(Service.GROUP, (0, "x", "A", S.SETUP), (1, "x", "A", S.TALKING), (1, "y", "A", S.LISTENING), (2, "y", "A", S.TALKING))
    assert ["already talking" in p for p in two.check()] == [True]
    listener = scenario(Service.BROADCAST, (0, "x", "A", S.LISTENING), (1, "x", "A", S.TALKING))
    assert "not possible in a BROADCAST call" in listener.check()[0]
    both = ((0, "x", "A", S.ACTIVE), (1, "x", "B", S.ACTIVE))
    assert "cannot pre-empt" in scenario(Service.POINT_TO_POINT, *both).check()[0]
    assert "must release it first" in scenario(Service.POINT_TO_POINT, *both, priorities=(3, 0)).check()[0]
    assert "out of order" in scenario(Service.GROUP, (5, "x", "A", S.LISTENING), (4, "x", "A", S.RELEASED)).check()[0]


# ---- codec


def test_frame_packing():
    assert len(codec.PARAMETER_BITS) == 76 and sum(codec.PARAMETER_BITS) == 260
    rng = np.random.default_rng(1)
    for _ in range(50):
        p = [int(rng.integers(0, 1 << b)) for b in codec.PARAMETER_BITS]
        assert codec.unpack(codec.pack(p)) == p
    for bad in (b"", bytes(33), bytes([0xD0]) * 32):
        with pytest.raises(ValueError):
            codec.unpack(bad)
    with pytest.raises(ValueError):
        codec.pack([64] + [0] * 75)


@needs_libgsm
def test_published_homing_frame():
    """Tables 4.1 a and b of TS 100 961: the answer of the encoder to 160 samples of value 8, and the way back."""
    coder = codec.FullRate(homing=True)
    frames = [coder.encode([8] * 160) for _ in range(2)]
    assert [tuple(codec.unpack(f)) for f in frames] == [codec.DECODER_HOMING] * 2
    decoder = codec.FullRate(homing=True)
    assert [list(decoder.decode(f)) for f in frames] == [[8] * 160] * 2


@needs_libgsm
def test_codec_input_is_checked():
    c = codec.FullRate()
    with pytest.raises(ValueError):
        c.decode(b"\0" * 33)
    with pytest.raises(ValueError):
        c.encode([0] * 159)


def test_missing_library():
    with pytest.raises(codec.CodecUnavailable):
        codec.FullRate(library="/nonexistent/libgsm.so")


def test_codec_from_metadata():
    good = {"codec": "GSM-FR", "origin": "LAB_GENERATED"}
    assert audio.identify(good, codec.pack([0] * 76)) == (audio.CODECS["GSM-FR"], [])
    assert audio.identify(good, bytes(33))[1] and audio.identify(good, b"\xd0" * 32)[1]
    assert audio.identify({"codec": "GSM-FR"}, codec.pack([0] * 76))[1] == ["the origin must be LAB_GENERATED or OWNER_SUPPLIED"]
    assert audio.identify({}, b"")[0].status == "UNKNOWN"
    assert audio.identify({"codec": "AMR", "origin": "LAB_GENERATED"}, b"")[0].status == "UNSUPPORTED"


# ---- measurements against signals with known results


def test_levels_and_spectrum_of_a_tone():
    t = np.arange(8000) / 8000
    x = 0.5 * np.sin(2 * np.pi * 1000 * t)
    m = audio.levels(x)
    assert m.rms_dbfs == pytest.approx(20 * math.log10(0.5 / math.sqrt(2)), abs=0.01)
    assert m.peak_dbfs == pytest.approx(20 * math.log10(0.5), abs=0.01)
    assert (m.clipped, m.silent_share) == (0, 0.0)
    times, frequencies, level = audio.spectrogram(x)
    assert level.shape == (len(frequencies), len(times))
    assert set(frequencies[level.argmax(axis=0)]) == {1000.0}
    assert level.max() == pytest.approx(20 * math.log10(0.5), abs=0.01)


def test_segmental_snr():
    x = 0.5 * np.sin(2 * np.pi * 500 * np.arange(1600) / 8000)
    assert audio.segmental_snr(x, 0.9 * x) == pytest.approx(20.0, abs=1e-6)
    assert audio.segmental_snr(x, x) == 35 and audio.segmental_snr(x, -9 * x) == -10
    with pytest.raises(ValueError):
        audio.segmental_snr(np.zeros(160), np.zeros(160))


def test_wav_round_trip(tmp_path):
    x = audio.lab_speech("a-s")
    assert np.array_equal(x, audio.lab_speech("a-s"))
    audio.write_wav(tmp_path / "a.wav", x)
    assert np.abs(audio.read_wav(tmp_path / "a.wav") - x).max() <= 1 / 32768
    buffer = io.BytesIO()
    audio.write_wav(buffer, x)
    assert buffer.getvalue()[:4] == b"RIFF"


@needs_libgsm
def test_codec_changes_the_signal_but_keeps_it_recognisable():
    x = audio.lab_speech()
    y = audio.through_full_rate(x)
    assert len(y) == len(x) and 8 < audio.segmental_snr(x, y) < 30


def test_page():
    page = report.build(audio.lab_speech("a-s-i"))
    assert page == report.build(audio.lab_speech("a-s-i"))
    assert page.count("<audio") == (2 if audio.full_rate_available() else 1)
    assert not re.search(r"""(src|href)=["'](?!data:)""", page)  # nothing is loaded from elsewhere
    assert "Nothing on this page comes from a radio network" in page


def test_capability_list_is_current():
    assert capabilities.main(["--check"]) == 0
    data = json.loads(capabilities.DATA.read_text(encoding="utf-8"))
    assert {x["status"] for x in data["etcs"] + data["other"]} <= set(data["statuses"])
