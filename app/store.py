"""Saved runs, in 1 SQLite database (docs/SPEC.md, sections 7 and 8).

Rulings are written only together with the change to "complete". A run that is
still going or has failed therefore has no ruling that could be shown.
"""

import secrets
import sqlite3
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import asdict, dataclass, fields
from datetime import datetime, timezone
from pathlib import Path

from app.charge_sheet import ALLOWED_VERDICTS, ChargeSheet
from app.limits import day_start
from app.outputs import Ruling, Speech
from app.participants import ADVOCATES, JUDGES, PARTICIPANTS

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    version INTEGER NOT NULL CHECK (version IN (1, 2)),
    charge_sheet TEXT NOT NULL,
    first_verdict TEXT NOT NULL CHECK (first_verdict IN ('JUSTIFIED', 'NOT JUSTIFIED')),
    status TEXT NOT NULL CHECK (status IN ('running', 'complete', 'failed')),
    failed_participant TEXT,
    failure TEXT,
    final_verdict TEXT CHECK (final_verdict IN ('JUSTIFIED', 'NOT JUSTIFIED')),
    final_reason TEXT,
    started_from TEXT REFERENCES runs (id),
    CHECK ((final_verdict IS NULL) = (final_reason IS NULL))
);
CREATE TABLE IF NOT EXISTS parts (
    run_id TEXT NOT NULL REFERENCES runs (id),
    participant TEXT NOT NULL,
    model TEXT NOT NULL,
    status TEXT NOT NULL
        CHECK (status IN ('waiting', 'working', 'done', 'failed', 'stopped')),
    output TEXT,
    PRIMARY KEY (run_id, participant)
);
CREATE TABLE IF NOT EXISTS calls (
    id INTEGER PRIMARY KEY,
    run_id TEXT NOT NULL REFERENCES runs (id),
    participant TEXT NOT NULL,
    attempt INTEGER NOT NULL,
    model TEXT NOT NULL,
    reported_model TEXT,
    seconds REAL NOT NULL,
    input_tokens INTEGER,
    output_tokens INTEGER,
    cost REAL,
    result TEXT NOT NULL
);
"""

INTERRUPTED = "The server restarted during the run."


@dataclass(frozen=True)
class Part:
    model: str
    status: str


@dataclass(frozen=True)
class Call:
    """1 model call. Unknown amounts stay None: a stopped call may still cost money."""

    participant: str
    attempt: int
    model: str
    reported_model: str | None
    seconds: float
    input_tokens: int | None
    output_tokens: int | None
    cost: float | None
    result: str


@dataclass(frozen=True)
class RelatedRun:
    """A run of the same charge sheet that this run started from, or that started from it."""

    id: str
    version: int
    status: str


@dataclass(frozen=True)
class Run:
    id: str
    created_at: str
    version: int
    charge_sheet: ChargeSheet
    first_verdict: str
    status: str
    failed_participant: str | None
    failure: str | None
    final_verdict: str | None
    final_reason: str | None
    related: tuple["RelatedRun", ...]
    parts: dict[str, Part]
    speeches: dict[str, Speech]
    rulings: dict[str, Ruling]


class RunNotFound(LookupError):
    pass


class JudgmentRefused(ValueError):
    pass


class DailyLimitReached(Exception):
    pass


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Store:
    def __init__(self, path: Path | str, now: Callable[[], datetime] = _utc_now):
        self.path = str(path)
        self.now = now
        with self._open() as db:
            db.executescript(SCHEMA)

    @contextmanager
    def _open(self) -> Iterator[sqlite3.Connection]:
        """Open the database for 1 transaction: all of it is saved, or none."""
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys = ON")
            with db:
                yield db
        finally:
            db.close()

    def create_run(
        self,
        sheet: ChargeSheet,
        version: int,
        models: Mapping[str, str],
        first_verdict: str,
        started_from: str | None = None,
        daily_limit: int | None = None,
    ) -> str:
        """Save a new run. Every run counts towards the limit, including failed ones."""
        if first_verdict not in ALLOWED_VERDICTS:
            raise ValueError("The first verdict must be JUSTIFIED or NOT JUSTIFIED")
        run_id = secrets.token_urlsafe(16)
        with self._open() as db:
            # Counting and saving are 1 step, so 2 users cannot both take the last run.
            db.execute("BEGIN IMMEDIATE")
            if daily_limit is not None and self._count_today(db) >= daily_limit:
                raise DailyLimitReached
            db.execute(
                "INSERT INTO runs (id, created_at, version, charge_sheet, first_verdict,"
                " started_from, status) VALUES (?, ?, ?, ?, ?, ?, 'running')",
                (
                    run_id,
                    self._timestamp(self.now()),
                    version,
                    sheet.model_dump_json(),
                    first_verdict,
                    started_from,
                ),
            )
            db.executemany(
                "INSERT INTO parts (run_id, participant, model, status)"
                " VALUES (?, ?, ?, 'waiting')",
                [(run_id, p.key, models[p.key]) for p in PARTICIPANTS],
            )
        return run_id

    def runs_today(self) -> int:
        """Count the runs started since midnight in India."""
        with self._open() as db:
            return self._count_today(db)

    def _count_today(self, db: sqlite3.Connection) -> int:
        since = self._timestamp(day_start(self.now()))
        return db.execute("SELECT count(*) FROM runs WHERE created_at >= ?", (since,)).fetchone()[0]

    @staticmethod
    def _timestamp(moment: datetime) -> str:
        # Always UTC in 1 format, so that saved times can be compared as text.
        return moment.astimezone(timezone.utc).isoformat(timespec="seconds")

    def set_status(self, run_id: str, participant: str, status: str) -> None:
        with self._open() as db:
            db.execute(
                "UPDATE parts SET status = ? WHERE run_id = ? AND participant = ?",
                (status, run_id, participant),
            )

    def log_call(self, run_id: str, call: Call) -> None:
        values = asdict(call)
        with self._open() as db:
            db.execute(
                f"INSERT INTO calls (run_id, {', '.join(values)})"
                f" VALUES (?{', ?' * len(values)})",
                (run_id, *values.values()),
            )

    def calls(self, run_id: str) -> list[Call]:
        names = ", ".join(field.name for field in fields(Call))
        with self._open() as db:
            rows = db.execute(f"SELECT {names} FROM calls WHERE run_id = ? ORDER BY id", (run_id,))
            return [Call(**row) for row in rows]

    def save_speech(self, run_id: str, advocate: str, speech: Speech) -> None:
        with self._open() as db:
            db.execute(
                "UPDATE parts SET status = 'done', output = ?"
                " WHERE run_id = ? AND participant = ?",
                (speech.model_dump_json(), run_id, advocate),
            )

    def complete_run(self, run_id: str, rulings: Mapping[str, Ruling]) -> None:
        """Save all 3 rulings and mark the run complete, in 1 step."""
        if set(rulings) != {judge.key for judge in JUDGES}:
            raise ValueError("A complete run needs the ruling of each of the 3 judges")
        with self._open() as db:
            db.executemany(
                "UPDATE parts SET status = 'done', output = ?"
                " WHERE run_id = ? AND participant = ?",
                [(ruling.model_dump_json(), run_id, judge) for judge, ruling in rulings.items()],
            )
            changed = db.execute(
                "UPDATE runs SET status = 'complete' WHERE id = ? AND status = 'running'"
                " AND (SELECT count(*) FROM parts WHERE run_id = runs.id"
                "      AND status = 'done' AND output IS NOT NULL) = ?",
                (run_id, len(PARTICIPANTS)),
            ).rowcount
            if changed != 1:
                raise ValueError("Only a running run with all 7 outputs can be completed")

    def save_judgment(self, run_id: str, verdict: str, reason: str) -> None:
        """Save the user's final verdict and reason. This can be done once."""
        reason = reason.strip()
        if verdict not in ALLOWED_VERDICTS or not reason:
            raise JudgmentRefused("A final judgment needs a verdict and a reason")
        with self._open() as db:
            changed = db.execute(
                "UPDATE runs SET final_verdict = ?, final_reason = ?"
                " WHERE id = ? AND status = 'complete' AND final_verdict IS NULL",
                (verdict, reason, run_id),
            ).rowcount
        if changed != 1:
            raise JudgmentRefused("Only a complete run without a final judgment can be judged")

    def fail_run(self, run_id: str, failure: str, participant: str | None = None) -> None:
        with self._open() as db:
            self._fail(db, run_id, failure, participant)

    def fail_interrupted_runs(self) -> int:
        """Mark runs that a server restart cut off. Call once, before serving."""
        with self._open() as db:
            ids = [row["id"] for row in db.execute("SELECT id FROM runs WHERE status = 'running'")]
            for run_id in ids:
                self._fail(db, run_id, INTERRUPTED, None)
        return len(ids)

    @staticmethod
    def _fail(db: sqlite3.Connection, run_id: str, failure: str, participant: str | None) -> None:
        changed = db.execute(
            "UPDATE runs SET status = 'failed', failure = ?, failed_participant = ?"
            " WHERE id = ? AND status = 'running'",
            (failure, participant, run_id),
        ).rowcount
        if changed:
            db.execute(
                "UPDATE parts SET status = CASE WHEN participant = ? THEN 'failed'"
                " ELSE 'stopped' END WHERE run_id = ? AND status IN ('waiting', 'working')",
                (participant, run_id),
            )

    def get_run(self, run_id: str) -> Run:
        with self._open() as db:
            run = db.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
            if run is None:
                raise RunNotFound(run_id)
            rows = {
                row["participant"]: row
                for row in db.execute("SELECT * FROM parts WHERE run_id = ?", (run_id,))
            }
            related = db.execute(
                "SELECT id, version, status FROM runs WHERE id = ? OR started_from = ?"
                " ORDER BY created_at, rowid",
                (run["started_from"], run_id),
            ).fetchall()
        return Run(
            id=run["id"],
            created_at=run["created_at"],
            version=run["version"],
            charge_sheet=ChargeSheet.model_validate_json(run["charge_sheet"]),
            first_verdict=run["first_verdict"],
            status=run["status"],
            failed_participant=run["failed_participant"],
            failure=run["failure"],
            final_verdict=run["final_verdict"],
            final_reason=run["final_reason"],
            related=tuple(RelatedRun(**row) for row in related),
            parts={p.key: Part(rows[p.key]["model"], rows[p.key]["status"]) for p in PARTICIPANTS},
            speeches={
                a.key: Speech.model_validate_json(rows[a.key]["output"])
                for a in ADVOCATES
                if rows[a.key]["output"]
            },
            rulings={
                j.key: Ruling.model_validate_json(rows[j.key]["output"])
                for j in JUDGES
                if run["status"] == "complete"
            },
        )
