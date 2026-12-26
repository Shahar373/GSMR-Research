from dataclasses import replace

import pytest
from s16audit import identity, inventory

ENTRIES = inventory.load()


def test_known_value():
    """A fixed vector for other implementations of fx1. The hash input is spelled out in docs/fixture-identity.md."""
    import hashlib

    text = "fx1\nETCS\nRADIO\n2.1\n80\n100280000BB8800C01C6\n"
    data = bytes.fromhex("100280000BB8800C01C6")
    assert identity.content_id("RADIO", "2.1", 80, data) == "fx1-" + hashlib.sha256(text.encode()).hexdigest()[:32] == KNOWN


KNOWN = "fx1-d6cb29cfc3375134732f0a6ed5b4a2d4"


def test_what_the_content_id_depends_on():
    a = identity.content_id("RADIO", "2.1", 16, b"\x01\x02")
    assert a != identity.content_id("RADIO", "2.2", 16, b"\x01\x02")
    assert a != identity.content_id("RADIO", "2.1", 15, b"\x01\x02")
    b = identity.content_id("BALISE", "2.1", 16, b"\x01\x02")
    assert b == identity.content_id("BALISE", None, 16, b"\x01\x02") != identity.content_id("LOOP", None, 16, b"\x01\x02")


@pytest.mark.parametrize(("length", "data"), [(17, b"\x01\x02"), (8, b"\x01\x02"), (15, b"\x01\x03")])
def test_ambiguous_input_is_refused(length, data):
    with pytest.raises(ValueError, match="oct"):
        identity.content_id("BALISE", None, length, data)


def test_inventory_counts():
    x = identity.index(ENTRIES)
    assert (x["entries"], x["distinct_ids"], x["distinct_occurrences"], x["distinct_contents"]) == (1077, 1066, 1066, 1020)
    assert len(x["duplicate_ids"]) == 11 and all(len(v) == 2 for v in x["duplicate_ids"].values())
    assert x["colliding_ids"] == [] and x["colliding_occurrences"] == []
    assert len(x["shared_contents"]) == 46


def test_identity_survives_a_reorganisation():
    """S16-014: a position in the sorted list moves when a file is added, the identity does not."""
    first = ENTRIES[0]
    added = replace(first, file="aaa-new.json", id="new", source={**first.source, "file": "new.mdb", "step": 1})
    before = {i: identity.occurrence_id(e) for i, e in enumerate(ENTRIES)}
    after = {i: identity.occurrence_id(e) for i, e in enumerate([added, *ENTRIES])}
    assert sum(before[i] == after[i] for i in before) == 0
    assert set(before.values()) < set(after.values())
    renamed = replace(first, file="other.json", id="other")
    assert identity.occurrence_id(renamed) == identity.occurrence_id(first) or first.origin == "LAB_GENERATED"
    assert identity.entry_content_id(renamed) == identity.entry_content_id(first)
