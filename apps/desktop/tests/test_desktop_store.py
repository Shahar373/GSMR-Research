"""Experiment database: contents, migrations, interrupted recordings, damaged and foreign files."""

import sqlite3

import pytest

from gsmr_analyzer.storage import store as module
from gsmr_analyzer.storage.store import MIGRATIONS, NewerDatabase, SettingsStore, Store


@pytest.fixture
def path(tmp_path):
    return tmp_path / "history.sqlite3"


def save(store, events, name="Test", scenario="NORMAL"):
    number = store.create(name, scenario, 1, "illustrative", "0.1.0", [[0.0, {}]])
    store.append(number, events)
    store.finish(number)
    return number


def test_events_survive_a_restart(path, make_events):
    events = make_events(3000, "VALIDATION_ERRORS")
    store = Store(path)
    number = save(store, events, "ניסוי SIM-TRAIN-01 / א")
    store.set_marks(number, {events[4].no: (True, "הערה with SIM-CELL-A"), events[9].no: (True, "")})
    store.close()
    store = Store(path)
    meta, loaded, marks = store.load(number)
    assert loaded == events
    assert meta["name"] == "ניסוי SIM-TRAIN-01 / א" and meta["state"] == "COMPLETE" and meta["synthetic"] is True
    assert (meta["event_count"], meta["first_ms"], meta["last_ms"]) == (3000, events[0].t_ms, events[-1].t_ms)
    assert marks == {events[4].no: (True, "הערה with SIM-CELL-A"), events[9].no: (True, "")}
    store.close()


def test_edit_search_delete(path, make_events):
    store, events = Store(path), make_events(20)
    a, b = save(store, events, "First 50%"), save(store, events, "Second", "MOBILITY")
    store.set_mark(b, 3, False, "unusual_note")
    assert [r["id"] for r in store.experiments()] == [b, a]
    assert [r["id"] for r in store.experiments("50%")] == [a]
    assert [r["id"] for r in store.experiments("%")] == [a]  # not a wildcard
    assert [r["id"] for r in store.experiments("unusual_")] == [b]
    assert [r["id"] for r in store.experiments("mobil")] == [b]
    store.rename(a, "  New   name ")
    store.set_notes(a, "text")
    assert store.experiment(a)["name"] == "New name" and store.experiment(a)["notes"] == "text"
    store.set_mark(b, 3, False, "")
    assert store.marks(b) == {}
    store.delete(b)
    assert [r["id"] for r in store.experiments()] == [a]
    assert store.db.execute("SELECT count(*) FROM events WHERE experiment_id = ?", (b,)).fetchone()[0] == 0
    for bad in (lambda: store.rename(a, "   "), lambda: store.load(b), lambda: store.rename(b, "x")):
        with pytest.raises((ValueError, KeyError)):
            bad()
    store.close()


def test_interrupted_recording_is_recovered(path, make_events):
    events = make_events(100)
    store = Store(path)
    number = store.create("Cut", "NORMAL", 1, "illustrative", "0.1.0", [[0.0, {}]])
    store.append(number, events[:60])
    store.db.close()  # the application ends without finish()
    store = Store(path)
    meta, loaded, _ = store.load(number)
    assert store.recovered == 1 and meta["state"] == "RECOVERED" and meta["event_count"] == 60 and loaded == events[:60]
    store.close()
    assert Store(path).recovered == 0


def test_a_batch_is_written_as_a_whole_or_not_at_all(path, make_events):
    events, store = make_events(10), Store(path)
    number = store.create("x", "NORMAL", 1, "illustrative", "0.1.0", [])
    store.append(number, events[:5])
    with pytest.raises(sqlite3.IntegrityError):
        store.append(number, events[5:] + events[:1])
    assert store.load(number)[1] == events[:5]


NEXT = "ALTER TABLE experiments ADD COLUMN extra TEXT NOT NULL DEFAULT 'x';\nCREATE INDEX i ON events (experiment_id, t_ms);\n"


def test_migration_keeps_the_data_and_makes_a_copy(path, make_events):
    events = make_events(50)
    store = Store(path)
    number = save(store, events)
    store.close()
    store = Store(path, [*MIGRATIONS, NEXT])
    assert store.version == len(MIGRATIONS) + 1 and store.load(number)[1] == events and store.experiment(number)["extra"] == "x"
    store.close()
    copy = Store(f"{path}.before-v{len(MIGRATIONS) + 1}")
    assert copy.version == len(MIGRATIONS) and copy.load(number)[1] == events
    copy.close()


def test_failed_migration_changes_nothing(path, make_events):
    store = Store(path)
    number = save(store, make_events(50))
    store.close()
    with pytest.raises(sqlite3.OperationalError):
        Store(path, [*MIGRATIONS, NEXT + "ALTER TABLE missing ADD COLUMN y;\n"])
    store = Store(path)
    assert store.version == len(MIGRATIONS) and "extra" not in store.experiment(number) and store.set_aside is None
    store.close()


def test_file_of_a_newer_version_is_refused_and_untouched(path):
    Store(path, [*MIGRATIONS, NEXT]).close()
    with pytest.raises(NewerDatabase):
        Store(path)
    assert [p.name for p in path.parent.iterdir()] == [path.name]


def test_damaged_file_is_set_aside(path, make_events):
    path.write_bytes(b"this is not a database" * 500)
    store = Store(path)
    assert store.set_aside and store.experiments() == []
    save(store, make_events(5))
    store.close()
    assert open(store.set_aside, "rb").read().startswith(b"this is not")


def test_damage_inside_the_file_is_found(path, make_events):
    store = Store(path)
    save(store, make_events(5000))
    store.close()
    data = bytearray(path.read_bytes())
    for page in range(len(data) // 4096 // 3, len(data) // 4096 * 2 // 3):
        data[page * 4096 : page * 4096 + 64] = b"\xff" * 64
    path.write_bytes(data)
    store = Store(path)
    assert store.set_aside and store.experiments() == []
    store.close()


def test_locked_file_is_not_set_aside(path, monkeypatch):
    Store(path).close()
    other = sqlite3.connect(path, isolation_level=None)
    other.execute("PRAGMA locking_mode = EXCLUSIVE")
    other.execute("BEGIN EXCLUSIVE")
    connect = sqlite3.connect
    monkeypatch.setattr(module.sqlite3, "connect", lambda p, timeout=0, **k: connect(p, timeout=0.05, **k))
    with pytest.raises(sqlite3.OperationalError):
        Store(path)
    other.close()
    assert not list(path.parent.glob("*.damaged*"))


def test_foreign_rows_are_refused(path, make_events):
    store = Store(path)
    number = save(store, make_events(5))
    store.db.execute("UPDATE events SET msg = 'SOMETHING_REAL' WHERE no = 3")
    with pytest.raises(ValueError):
        store.load(number)
    with pytest.raises(sqlite3.IntegrityError):
        store.db.execute("UPDATE experiments SET synthetic = 0")
    store.close()


def test_large_history(path, make_events):
    events = make_events(100_000)
    store = Store(path)
    number = store.create("Large", "HIGH_ACTIVITY", 1002, "illustrative", "0.1.0", [])
    for i in range(0, len(events), 5000):
        store.append(number, events[i : i + 5000])
    store.finish(number)
    meta, loaded, _ = store.load(number)
    assert meta["event_count"] == 100_000 and loaded == events
    store.close()


def test_settings(tmp_path):
    path = tmp_path / "settings.sqlite3"
    s = SettingsStore(path)
    s.update({"config": {"language": "he"}, "layouts": {"שלי": "abc"}})
    s.set("x", 1)
    s.remove("x")
    s.close()
    s = SettingsStore(path)
    assert s.get("config") == {"language": "he"} and s.get("layouts") == {"שלי": "abc"} and s.get("x") is None
    s.close()
    path.write_bytes(b"garbage" * 1000)
    s = SettingsStore(path)
    assert s.values == {} and list(tmp_path.glob("settings.sqlite3.damaged-*"))
    s.close()
