"""Schedule reader without a window: order, partial writes, damaged input, limits, restart."""

import csv
import os
import random

import pytest
import s17lib as lib

from gsmr_analyzer.ui.schedule import Schedule


def drain(source, limit=100_000):
    """Everything until the reader waits or ends. Returns the sample numbers and whether it ended."""
    got = []
    for _ in range(limit):
        position = source.offset
        try:
            r = source.poll()
        except StopIteration:
            return got, True
        if r is not None:
            got.append(r.no)
        elif source.offset == position:
            return got, False
    raise AssertionError("the reader does not come to rest")


def test_10_000_rows_arrive_once_and_in_order(make, recs):
    wanted = [(i * 7) % len(recs) for i in range(10_000)]
    got, ended = drain(Schedule(make(wanted, end="END\n"), recs))
    assert ended and got == wanted


def test_row_10_001_is_refused(make, recs):
    source = Schedule(make([0] * 10_001), recs)
    with pytest.raises(ValueError, match="10000"):
        drain(source)
    assert source.sequence == 10_000


def test_a_row_written_byte_by_byte_is_read_once(make, recs):
    """The cut also falls inside the UTF-8 bytes of a Hebrew remark."""
    path = make(header="index,sample,fixture,remark")
    source = Schedule(path, recs)
    assert drain(source) == ([], False)
    row = f"0,5,{recs[5].fixture_id},הערה\n".encode()
    for i in range(len(row)):
        assert source.poll() is None and source.sequence == 0
        with path.open("ab") as f:
            f.write(row[i : i + 1])
    assert drain(source) == ([5], False)


@pytest.mark.parametrize("seed", range(8))
def test_random_write_sizes_and_read_times(tmp_path, recs, seed):
    rng = random.Random(seed)
    wanted = [rng.randrange(len(recs)) for _ in range(400)]
    data = f"{lib.HEADER}\n{lib.rows(recs, wanted)}END\n".encode()
    path = tmp_path / "s.csv"
    path.write_bytes(b"")
    source, got, position, ended = Schedule(path, recs), [], 0, False
    while not ended:
        if position < len(data) and rng.random() < 0.6:
            size = rng.choice((1, 2, 17, 90, 700))
            with path.open("ab") as f:
                f.write(data[position : position + size])
            position += size
        if rng.random() < 0.7:
            part, ended = drain(source)
            got += part
    assert got == wanted


@pytest.mark.parametrize("text", ["\ufeffindex,sample,fixture\n{row}END\n", "index,sample,fixture\r\n{row}END\r\n", "fixture,extra,sample,index\n{turned}END\n"],
                         ids=["byte-order-mark", "crlf", "other-column-order"])  # fmt: skip
def test_accepted_file_variants(tmp_path, recs, text):
    row, turned = f"0,3,{recs[3].fixture_id}\n", f"{recs[3].fixture_id},x,3,0\n"
    path = tmp_path / "v.csv"
    path.write_bytes(text.format(row=row, turned=turned).encode())
    assert drain(Schedule(path, recs)) == ([3], True)


def test_a_file_without_an_end_waits_and_goes_on(make, recs):
    path = make([1, 2])
    source = Schedule(path, recs)
    assert drain(source) == ([1, 2], False)
    assert all(source.poll() is None for _ in range(50))
    with path.open("a") as f:
        f.write(lib.rows(recs, [3], 2) + "END\n")
    assert drain(source) == ([3], True)


@pytest.mark.parametrize("line", ["1,0,{id}", "0,-1,{id}", "0,99999,{id}", "0,0,other", "0,0", "0,0,{id},x", "0,x,{id}", '0,0,"{id}', "0,,{id}", "0,0,{id}\0", "0,0,\udcff"],
                         ids=["index", "negative", "outside", "identity", "short", "long", "text", "quote", "empty", "nul", "utf8"])  # fmt: skip
def test_malformed_rows_are_refused_and_not_delivered(tmp_path, recs, line):
    path = tmp_path / "bad.csv"
    path.write_bytes(f"{lib.HEADER}\n{line.format(id=recs[0].fixture_id)}\n".encode("utf-8", "surrogateescape"))
    source = Schedule(path, recs)
    source.poll()
    with pytest.raises((ValueError, csv.Error)):
        source.poll()
    assert source.sequence == 0


@pytest.mark.parametrize("header", ["a,b,c", "index,sample", "index,sample,fixture,sample", "index;sample;fixture", ""])
def test_wrong_headers_are_refused(make, recs, header):
    with pytest.raises(ValueError):
        drain(Schedule(make([0], header=header), recs))


def test_the_row_length_limit_holds_for_finished_and_unfinished_rows(tmp_path, recs):
    for end in ("\n", ""):
        path = tmp_path / "long.csv"
        path.write_text(f"{lib.HEADER}\n" + "x" * 5000 + end)
        with pytest.raises(ValueError, match="too long"):
            drain(Schedule(path, recs))


def test_a_shorter_file_is_noticed(make, recs):
    path = make([0, 1, 2, 3])
    source = Schedule(path, recs)
    drain(source)
    os.truncate(path, 40)
    with pytest.raises(ValueError, match="truncated"):
        source.poll()


def test_another_file_under_the_same_name_is_noticed(make, recs):
    path = make([0, 1, 2, 3])
    source = Schedule(path, recs)
    drain(source)
    other = make([4] * 9, name="new.csv")
    os.replace(other, path)
    with pytest.raises(ValueError, match="replaced"):
        source.poll()


def test_a_new_reader_starts_again_with_the_same_result(make, recs):
    path = make([5, 6, 7], end="END\n")
    assert drain(Schedule(path, recs)) == drain(Schedule(path, recs)) == ([5, 6, 7], True)


def test_repeated_fixture_names_are_told_apart_by_the_sample_number(make, recs):
    names = {}
    for r in recs:
        names.setdefault(r.fixture_id, []).append(r.no)
    repeated = [n for numbers in names.values() if len(numbers) > 1 for n in numbers]
    assert len(repeated) > 20, "the bundled data has repeated names"
    source = Schedule(make(repeated, end="END\n"), recs)
    assert drain(source) == (repeated, True)


def test_a_folder_or_a_missing_file_is_refused(tmp_path, recs):
    for path in (tmp_path, tmp_path / "missing.csv"):
        with pytest.raises(ValueError):
            Schedule(path, recs)
