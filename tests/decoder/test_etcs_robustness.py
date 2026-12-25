"""Damaged input: no exception, complete coverage of the bits, and no silent acceptance."""

import random
from pathlib import Path

import pytest
from railproto.bits import BitReader, BitWriter, OutOfBits
from railproto.etcs import decode, decode_balise, decode_loop, decode_radio
from railproto.fixtures import decode_fixture, load_file
from railproto.model import Verdict

ROOT = Path(__file__).resolve().parents[2]
ALL = load_file(ROOT / "decoder/fixtures/subset-076-6-3-excerpt.json") + load_file(ROOT / "decoder/fixtures/lab-etcs.json")
GOOD = [f for f in ALL if decode_fixture(f).verdict == Verdict.ACCEPTED]


def check(r):
    """The leaves tile the data without gap or overlap, parents enclose children, and issues lie inside."""
    position = 0
    for x in r.leaves():
        assert x.bit_offset == position and x.bit_length > 0
        position = x.bit_end
    assert position == r.bit_length
    for x in r.walk():
        if x.children:
            assert (x.children[0].bit_offset, x.children[-1].bit_end) == (x.bit_offset, x.bit_end)
    assert all(0 <= i.bit_offset and i.bit_offset + i.bit_length <= r.bit_length for i in r.issues)
    assert r.to_json()


@pytest.mark.parametrize("f", ALL, ids=lambda f: f.id)
def test_tiling(f):
    check(decode_fixture(f))


@pytest.mark.parametrize("f", [f for f in GOOD if f.kind != "RADIO"][::4], ids=lambda f: f.id)
def test_telegram_cut_at_every_bit(f):
    end = next((x.bit_end for x in decode_fixture(f).walk() if x.name == "Packet 255"))
    for bits in range(end):
        data = BitReader(f.data, f.bit_length)
        w = BitWriter()
        for _ in range(bits):
            w.write(data.read(1), 1)
        r = decode(w.to_bytes(), f.kind, bit_length=bits)
        check(r)
        assert r.verdict == Verdict.REJECTED, bits


@pytest.mark.parametrize("f", [f for f in GOOD if f.kind == "RADIO"][::4], ids=lambda f: f.id)
def test_message_cut_at_every_octet(f):
    for n in range(len(f.data)):
        r = decode_radio(f.data[:n], f.system_version)
        check(r)
        assert r.verdict == Verdict.REJECTED
        assert n < 3 or any(i.code == "MESSAGE_LENGTH" for i in r.issues)  # both header fields are present


def test_one_flipped_bit():
    for f in GOOD[::3]:
        for bit in range(f.bit_length):
            data = bytearray(f.data)
            data[bit // 8] ^= 0x80 >> bit % 8
            check(decode(bytes(data), f.kind, bit_length=f.bit_length, system_version=f.system_version))


def test_random_octets():
    rng = random.Random(7)
    for _ in range(3000):
        data = rng.randbytes(rng.randrange(0, 140))
        for kind in ("BALISE", "LOOP", "RADIO"):
            if data and kind != "RADIO":
                data = bytes([0xA1]) + data[1:]  # up link, version 2.1, so that packets are reached
            check(decode(data, kind))


def test_deterministic():
    for f in ALL:
        assert decode_fixture(f).to_json() == decode_fixture(f).to_json()


def test_no_state_between_calls():
    first = [decode_fixture(f).to_json() for f in ALL]
    assert [decode_fixture(f).to_json() for f in reversed(ALL)] == first[::-1]


def test_largest_loops():
    """N_ITER = 31 on two levels, more data than a telegram could carry."""
    w = BitWriter()
    rows = [(27, 8), (1, 2), (0, 13), (1, 2), (0, 15), (20, 7), (0, 1), (31, 5)] + [(0, 2), (1, 4), (20, 7)] * 31 + [(31, 5)]
    rows += ([(9, 15), (20, 7), (0, 1), (31, 5)] + [(0, 2), (1, 4), (20, 7)] * 31) * 31
    length = sum(n for _, n in rows)
    header = [(1, 1), (33, 7), (0, 1), (0, 3), (0, 3), (0, 2), (255, 8), (1, 10), (1, 14), (1, 1)]
    if length >= 1 << 13:
        length = (1 << 13) - 1  # the field cannot say more: the packet is cut
    rows[2] = (length, 13)
    for raw, n in [*header, *rows]:
        w.write(raw, n)
    r = decode_balise(w.to_bytes(), w.length)
    check(r)
    assert r.verdict == Verdict.REJECTED


def test_empty_and_too_long():
    assert decode_balise(b"").verdict == decode_loop(b"").verdict == decode_radio(b"").verdict == Verdict.REJECTED
    r = decode_radio(bytes(5000))
    assert r.verdict == Verdict.UNSUPPORTED and r.issues[0].code == "INPUT_TOO_LONG"
    check(r)


@pytest.mark.parametrize("args", [(b"\x00", "GSM"), (b"\x00", "BALISE", 9), (b"\x00", "BALISE", -1)])
def test_wrong_calls_raise(args):
    with pytest.raises(ValueError):
        decode(*args[:2], bit_length=args[2] if len(args) > 2 else None)


@pytest.mark.parametrize("version", ["", "2", "2.x", "9.0", "2.16", "²·1"])
def test_wrong_declared_version_raises(version):
    with pytest.raises(ValueError):
        decode_radio(b"\x00", version)


def test_bit_reader():
    r = BitReader(b"\xa5\x0f", 12)
    assert (r.read(1), r.read(3), r.peek(8), r.read(8), r.left) == (1, 2, 0x50, 0x50, 0)
    with pytest.raises(OutOfBits) as e:
        r.read(1)
    assert (e.value.position, e.value.wanted, e.value.available) == (12, 1, 0)
    with pytest.raises(ValueError):
        BitWriter().write(4, 2)
