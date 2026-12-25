"""Segmentation, state machine and link, including deliberately broken variants."""

import itertools
import random

import pytest
from fernlab import FernError, encode
from fernlab.link import Channel, Fault, Frame, Kind, Link, Receiver
from fernlab.machine import LINK, Machine, Table
from fernlab.samples import SAMPLES
from fernlab.segmentation import Reassembler, Segment, split

# ------------------------------------------------------------ segmentation


@pytest.mark.parametrize("length", [0, 1, 9, 10, 11, 100])
def test_reassembly_survives_reordering_and_repetition(length):
    payload = random.Random(length).randbytes(length)
    parts = split(payload, transfer=5, size=10)
    shuffled = parts[:-1] + parts[:-1]
    random.Random(1).shuffle(shuffled)
    joined = Reassembler()
    assert all(joined.add(s) is None for s in shuffled)
    assert joined.add(parts[-1]) == payload


def test_interleaved_transfers_do_not_mix():
    a, b = split(b"A" * 25, 1, 10), split(b"B" * 25, 2, 10)
    joined = Reassembler()
    done = [joined.add(s) for pair in zip(a, b, strict=True) for s in pair]
    assert done[-2:] == [b"A" * 25, b"B" * 25]


def test_missing_segments_are_named_and_nothing_partial_is_delivered():
    parts = split(b"x" * 30, 1, 10)
    joined = Reassembler()
    assert joined.add(parts[0]) is None and joined.add(parts[2]) is None
    assert joined.missing(1) == [1]


def test_conflicts_and_limits_are_errors():
    joined = Reassembler(max_octets=15, max_open=1)
    joined.add(Segment(1, 0, 3, b"abc"))
    with pytest.raises(FernError, match="TOO_MANY_TRANSFERS"):
        joined.add(Segment(2, 0, 2, b""))
    with pytest.raises(FernError, match="SEGMENT_CONFLICT"):
        joined.add(Segment(1, 0, 3, b"xyz"))
    joined.add(Segment(1, 0, 3, b"a" * 10))
    with pytest.raises(FernError, match="TRANSFER_TOO_LONG"):
        joined.add(Segment(1, 1, 3, b"a" * 10))
    joined.add(Segment(1, 0, 3, b"a"))
    with pytest.raises(FernError, match="count changed"):
        joined.add(Segment(1, 1, 4, b"a"))
    with pytest.raises(FernError, match="SEGMENT_INVALID"):
        joined.add(Segment(1, 3, 3, b"a"))


# ------------------------------------------------------------ state machine


def test_link_table_is_complete():
    assert LINK.problems() == []


def test_table_check_finds_planted_gaps():
    broken = Table("broken", "A", frozenset({"go"}), {("A", "go"): "B", ("C", "go"): "A"})
    assert broken.problems() == ["unspecified: B + go", "unreachable: C", "no way back to A: B"]


def test_unexpected_event_is_reported_and_changes_nothing():
    table = Table("t", "A", frozenset({"go", "stop"}), {("A", "go"): "B", ("B", "stop"): "A"})
    machine = Machine(table)
    assert not machine.fire("stop")
    assert machine.state == "A" and machine.issues[0].code == "EVENT_UNEXPECTED"
    with pytest.raises(ValueError):
        machine.fire("typo")


def test_diagram_contains_every_rule():
    assert sum("-->" in line for line in LINK.mermaid().splitlines()) == len(LINK.rules) + 1


# ------------------------------------------------------------ link

PAYLOADS = [b"one", b"one", b"two"]  # equal neighbours expose confusion between repeats and new data


def run(faults, receiver=None, attempts=3):
    """Send PAYLOADS; return how many sends were confirmed and what arrived."""
    link = Link(Channel(faults), receiver or Receiver(), max_attempts=attempts)
    confirmed = 0
    try:
        link.open()
        for p in PAYLOADS:
            link.send(p)
            confirmed += 1
        link.close()
    except FernError as exc:
        assert exc.issue.code == "LINK_FAILED"
    assert link.machine.state == "CLOSED"
    assert link.machine.issues == []
    return confirmed, link.receiver.delivered


def violations(make_receiver):
    """Count fault scripts that break: in order, no duplicates, nothing confirmed is missing."""
    bad = 0
    for faults in itertools.product(Fault, repeat=7):
        confirmed, delivered = run(faults, make_receiver())
        in_order = delivered == PAYLOADS[: len(delivered)]
        bad += not (in_order and confirmed <= len(delivered) <= confirmed + 1)
    return bad


def test_link_invariants_hold_for_every_fault_script_of_length_seven():
    assert violations(Receiver) == 0  # 4**7 = 16384 scripts


def test_the_invariants_catch_broken_receivers():
    class ForgetsSequence(Receiver):
        def handle(self, frame):
            self.expected = frame.sequence
            return super().handle(frame)

    class ConfirmsWithoutDelivering(Receiver):
        def handle(self, frame):
            if frame.kind is Kind.DATA and frame.payload == b"two":
                return Frame(Kind.ACK, frame.sequence)
            return super().handle(frame)

    assert violations(ForgetsSequence) > 0
    assert violations(ConfirmsWithoutDelivering) > 0


def test_failure_is_reported_upwards_after_the_last_attempt():
    link = Link(Channel([Fault.NONE, Fault.NONE, *[Fault.LOSE] * 4]), max_attempts=4)
    link.open()
    with pytest.raises(FernError, match="LINK_FAILED"):
        link.send(b"lost")
    assert link.machine.history[-1] == ("OPEN", "gave_up", "CLOSED")
    with pytest.raises(FernError, match="LINK_NOT_OPEN"):
        link.send(b"again")


def test_message_over_segments_over_lossy_link():
    wire = encode(SAMPLES["report"])
    faults = [Fault.NONE, Fault.LOSE, Fault.CORRUPT, Fault.REPEAT] * 5
    link, joined = Link(Channel(faults), max_attempts=6), Reassembler()
    parts = split(wire, 1, 16)
    link.open()
    for part in parts:
        link.send(part.data)
    out = [joined.add(Segment(1, i, len(parts), d)) for i, d in enumerate(link.receiver.delivered)]
    assert out[-1] == wire
