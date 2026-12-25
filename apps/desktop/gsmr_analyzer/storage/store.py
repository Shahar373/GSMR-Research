"""SQLite storage of experiments. Plain Python, no Qt.

A ``Store`` belongs to one thread. The user interface reaches it through ``storage.service``.
"""

from __future__ import annotations

import json
import os
import sqlite3
import time
from collections.abc import Callable, Iterable
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from ..core.events import Event

SCHEMA_V1 = """
CREATE TABLE experiments (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL CHECK (length(name) BETWEEN 1 AND 200),
    notes TEXT NOT NULL DEFAULT '',
    created_utc TEXT NOT NULL,
    state TEXT NOT NULL CHECK (state IN ('RECORDING', 'COMPLETE', 'RECOVERED')),
    synthetic INTEGER NOT NULL DEFAULT 1 CHECK (synthetic = 1),
    scenario TEXT NOT NULL,
    seed INTEGER NOT NULL,
    adapter TEXT NOT NULL,
    app_version TEXT NOT NULL,
    params_log TEXT NOT NULL,
    event_count INTEGER NOT NULL DEFAULT 0,
    first_ms INTEGER,
    last_ms INTEGER
);
CREATE TABLE events (
    experiment_id INTEGER NOT NULL REFERENCES experiments(id) ON DELETE CASCADE,
    no INTEGER NOT NULL,
    t_ms INTEGER NOT NULL,
    direction TEXT NOT NULL,
    layer TEXT NOT NULL,
    category TEXT NOT NULL,
    msg TEXT NOT NULL,
    endpoint TEXT NOT NULL,
    status TEXT NOT NULL,
    channel INTEGER NOT NULL,
    level_db REAL NOT NULL,
    txn INTEGER NOT NULL,
    raw BLOB NOT NULL,
    args TEXT NOT NULL,
    PRIMARY KEY (experiment_id, no)
) WITHOUT ROWID;
CREATE TABLE marks (
    experiment_id INTEGER NOT NULL REFERENCES experiments(id) ON DELETE CASCADE,
    no INTEGER NOT NULL,
    bookmark INTEGER NOT NULL DEFAULT 0,
    note TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (experiment_id, no)
) WITHOUT ROWID;
"""

# Provenance. Measurements have no table: spectra of radio hardware are never stored.
SCHEMA_V2 = """
ALTER TABLE experiments ADD COLUMN origin TEXT NOT NULL DEFAULT 'SIMULATED' CHECK (origin IN ('SIMULATED', 'LAB_GENERATED'));
ALTER TABLE experiments ADD COLUMN declaration TEXT NOT NULL DEFAULT '[]';
ALTER TABLE events ADD COLUMN origin TEXT NOT NULL DEFAULT 'SIMULATED' CHECK (origin IN ('SIMULATED', 'LAB_GENERATED'));
ALTER TABLE events ADD COLUMN source TEXT NOT NULL DEFAULT 'simulation';
ALTER TABLE events ADD COLUMN utc_us INTEGER NOT NULL DEFAULT 0;
ALTER TABLE events ADD COLUMN container TEXT NOT NULL DEFAULT 'DEMO-TLV';
"""

# Migration n (counted from 1) brings the schema from version n - 1 to n. Never change a released entry; append.
MIGRATIONS: list[str] = [SCHEMA_V1, SCHEMA_V2]
COLUMNS = ("no, t_ms, direction, layer, category, msg, endpoint, status, channel, level_db, txn, raw, args, origin, source, utc_us,"
           " container")  # fmt: skip


class NewerDatabase(Exception):
    """The file was written by a newer version of the application."""


def _statements(script: str) -> Iterable[str]:
    part = ""
    for line in script.splitlines():
        part += line + "\n"
        if sqlite3.complete_statement(part):
            yield part
            part = ""


class Store:
    def __init__(self, path: Path | str, migrations: list[str] | None = None):
        self.path = str(path)
        self.migrations = MIGRATIONS if migrations is None else migrations
        self.set_aside: str | None = None  # path of a damaged file that was moved away
        self.recovered = 0  # experiments whose recording was interrupted
        try:
            self._open()
        except NewerDatabase:
            self.db.close()
            raise
        except sqlite3.DatabaseError as exc:
            if self.path == ":memory:" or isinstance(exc, sqlite3.OperationalError):
                raise  # locked, read-only or no space: the file may be fine, so leave it alone
            self._set_aside()
            self._open()

    # ---- opening
    def _open(self) -> None:
        self.db = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.execute("PRAGMA journal_mode = WAL")  # raises for a file that is not a database
        self.db.execute("PRAGMA synchronous = NORMAL")  # a power cut may lose the last batch but not damage the file
        verdict = self.db.execute("PRAGMA quick_check(1)").fetchone()[0]
        if verdict != "ok":
            raise sqlite3.DatabaseError(verdict)
        self._migrate()
        self._recover()

    def _set_aside(self) -> None:
        db = getattr(self, "db", None)
        if db is not None:
            db.close()
        target = f"{self.path}.damaged-{time.strftime('%Y%m%d-%H%M%S')}"
        for suffix in ("", "-wal", "-shm"):
            if os.path.exists(self.path + suffix):
                os.replace(self.path + suffix, target + suffix)
        self.set_aside = target

    @property
    def version(self) -> int:
        return self.db.execute("PRAGMA user_version").fetchone()[0]

    def _migrate(self) -> None:
        have, want = self.version, len(self.migrations)
        if have > want:
            raise NewerDatabase(f"schema {have}, this application knows {want}")
        if 0 < have < want and self.path != ":memory:":
            copy = sqlite3.connect(f"{self.path}.before-v{want}")
            with copy:
                self.db.backup(copy)
            copy.close()
        for number in range(have, want):
            with self.transaction():  # one migration is applied as a whole or not at all
                for statement in _statements(self.migrations[number]):
                    self.db.execute(statement)
                self.db.execute(f"PRAGMA user_version = {number + 1}")

    def _recover(self) -> None:
        """Recordings that were running when the application ended keep every batch that was written."""
        rows = self.db.execute("SELECT id FROM experiments WHERE state = 'RECORDING'").fetchall()
        for row in rows:
            self._close_experiment(row["id"], "RECOVERED")
        self.recovered = len(rows)

    @contextmanager
    def transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield self.db
        except BaseException:
            self.db.execute("ROLLBACK")
            raise
        self.db.execute("COMMIT")

    def close(self) -> None:
        self.db.close()

    # ---- experiments
    def create(self, name: str, scenario: str, seed: int, adapter: str, app_version: str, params_log: list,
               origin: str = "SIMULATED", declaration: list | None = None) -> int:  # fmt: skip
        with self.transaction():
            cur = self.db.execute(
                "INSERT INTO experiments (name, created_utc, state, scenario, seed, adapter, app_version, params_log, origin, declaration)"
                " VALUES (?, ?, 'RECORDING', ?, ?, ?, ?, ?, ?, ?)",
                (_name(name), datetime.now(UTC).isoformat(timespec="seconds"), scenario, seed, adapter, app_version,
                 json.dumps(params_log), origin, json.dumps(declaration or [])),
            )  # fmt: skip
        return cur.lastrowid

    def append(self, experiment: int, events: Iterable[Event]) -> int:
        rows = [(experiment, e.no, e.t_ms, e.direction, e.layer, e.category, e.msg, e.endpoint, e.status, e.channel, e.level_db,
                 e.txn, e.raw, json.dumps(e.args, ensure_ascii=False), e.origin, e.source, e.utc_us, e.container) for e in events]  # fmt: skip
        with self.transaction():
            self.db.executemany(f"INSERT INTO events (experiment_id, {COLUMNS}) VALUES ({','.join('?' * 18)})", rows)
        return len(rows)

    def finish(self, experiment: int, params_log: list | None = None, declaration: list | None = None) -> None:
        for column, value in (("params_log", params_log), ("declaration", declaration)):
            if value is not None:
                self._update(experiment, column, json.dumps(value))
        self._close_experiment(experiment, "COMPLETE")

    def _close_experiment(self, experiment: int, state: str) -> None:
        with self.transaction():
            self.db.execute(
                "UPDATE experiments SET state = ?, (event_count, first_ms, last_ms) ="
                " (SELECT count(*), min(t_ms), max(t_ms) FROM events WHERE experiment_id = ?) WHERE id = ?",
                (state, experiment, experiment),
            )

    def rename(self, experiment: int, name: str) -> None:
        self._update(experiment, "name", _name(name))

    def set_notes(self, experiment: int, notes: str) -> None:
        self._update(experiment, "notes", notes)

    def _update(self, experiment: int, column: str, value: str) -> None:
        with self.transaction():
            if self.db.execute(f"UPDATE experiments SET {column} = ? WHERE id = ?", (value, experiment)).rowcount != 1:
                raise KeyError(experiment)

    def delete(self, experiment: int) -> None:
        with self.transaction():
            self.db.execute("DELETE FROM experiments WHERE id = ?", (experiment,))

    def experiments(self, search: str = "") -> list[dict]:
        """Newest first. The search covers names, notes, scenarios and event notes."""
        text = "%" + search.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        rows = self.db.execute(
            "SELECT * FROM experiments x WHERE name LIKE :q ESCAPE '\\' OR notes LIKE :q ESCAPE '\\' OR scenario LIKE :q ESCAPE '\\'"
            " OR EXISTS (SELECT 1 FROM marks m WHERE m.experiment_id = x.id AND m.note LIKE :q ESCAPE '\\') ORDER BY id DESC",
            {"q": text},
        )
        return [self._meta(r) for r in rows]

    def experiment(self, experiment: int) -> dict:
        row = self.db.execute("SELECT * FROM experiments WHERE id = ?", (experiment,)).fetchone()
        if row is None:
            raise KeyError(experiment)
        return self._meta(row)

    @staticmethod
    def _meta(row: sqlite3.Row) -> dict:
        meta = dict(row)
        meta["synthetic"] = bool(meta["synthetic"])
        meta["params_log"], meta["declaration"] = json.loads(meta["params_log"]), json.loads(meta["declaration"])
        return meta

    def load(self, experiment: int) -> tuple[dict, list[Event], dict[int, tuple[bool, str]]]:
        """Metadata, events and marks. Rows that this application could not have written are refused."""
        meta = self.experiment(experiment)
        events = []
        cur = self.db.execute(
            f"SELECT {COLUMNS} FROM events WHERE experiment_id = ? ORDER BY no", (experiment,))  # fmt: skip
        while rows := cur.fetchmany(2000):
            for row in rows:
                event = Event(*tuple(row)[:12], json.loads(row["args"]), *tuple(row)[13:])
                event.check()
                events.append(event)
        return meta, events, self.marks(experiment)

    # ---- bookmarks and notes
    def set_mark(self, experiment: int, no: int, bookmark: bool, note: str) -> None:
        self.set_marks(experiment, {no: (bookmark, note)})

    def set_marks(self, experiment: int, marks: dict[int, tuple[bool, str]]) -> None:
        with self.transaction():
            for no, (bookmark, note) in marks.items():
                if bookmark or note:
                    self.db.execute("INSERT OR REPLACE INTO marks VALUES (?, ?, ?, ?)", (experiment, no, int(bookmark), note))
                else:
                    self.db.execute("DELETE FROM marks WHERE experiment_id = ? AND no = ?", (experiment, no))

    def marks(self, experiment: int) -> dict[int, tuple[bool, str]]:
        rows = self.db.execute("SELECT no, bookmark, note FROM marks WHERE experiment_id = ?", (experiment,))
        return {r["no"]: (bool(r["bookmark"]), r["note"]) for r in rows}


def _name(name: str) -> str:
    name = " ".join(name.split())[:200]
    if not name:
        raise ValueError("an experiment needs a name")
    return name


class SettingsStore:
    """Small key-value file. It is read once at start and written on change."""

    def __init__(self, path: Path | str):
        self.path = str(path)
        try:
            self._load()
        except sqlite3.OperationalError:
            raise
        except (sqlite3.DatabaseError, ValueError):
            self.db.close()
            os.replace(self.path, f"{self.path}.damaged-{time.strftime('%Y%m%d-%H%M%S')}")
            self._load()

    def _load(self) -> None:
        self.db = sqlite3.connect(self.path, timeout=10)
        self.db.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL) WITHOUT ROWID")
        self.db.commit()
        self.values = {k: json.loads(v) for k, v in self.db.execute("SELECT key, value FROM settings")}

    def get(self, key: str, default=None):
        return self.values.get(key, default)

    def set(self, key: str, value) -> None:
        self.update({key: value})

    def update(self, values: dict) -> None:
        with self.db:
            self.db.executemany("INSERT OR REPLACE INTO settings VALUES (?, ?)", [(k, json.dumps(v)) for k, v in values.items()])
        self.values.update(values)

    def remove(self, key: str) -> None:
        with self.db:
            self.db.execute("DELETE FROM settings WHERE key = ?", (key,))
        self.values.pop(key, None)

    def close(self) -> None:
        self.db.close()
