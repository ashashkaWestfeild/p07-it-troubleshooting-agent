"""SQLite persistence. Owner: Pritesh.

Three tables: sessions (working memory), turns (short-term memory) and
incidents (long-term, episodic memory). Every row is keyed by user_id, so one
user cannot read another's data.

All queries are parameterised. This layer stores what it is given: the caller
must reject secrets (nlu.guard.check_input) before saving anything.
"""
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from app import config
from app.models import Category, Incident, SessionState, Turn

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS sessions (
        user_id    TEXT NOT NULL,
        session_id TEXT NOT NULL,
        state      TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        PRIMARY KEY (user_id, session_id))""",
    """CREATE TABLE IF NOT EXISTS turns (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id    TEXT NOT NULL,
        session_id TEXT NOT NULL,
        role       TEXT NOT NULL,
        text       TEXT NOT NULL,
        created_at TEXT NOT NULL)""",
    # One incident per problem: a session that moves from Wi-Fi to printer keeps both.
    """CREATE TABLE IF NOT EXISTS incidents (
        user_id    TEXT NOT NULL,
        session_id TEXT NOT NULL,
        category   TEXT NOT NULL,
        data       TEXT NOT NULL,
        created_at TEXT NOT NULL,
        PRIMARY KEY (user_id, session_id, category))""",
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


class MemoryStore:
    def __init__(self, path: Path | str = config.DB_PATH):
        self.path = Path(path)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        """Open a connection, commit on success, roll back on error, always close.

        A new connection per operation keeps the store safe to use from the
        API's worker threads.
        """
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path, timeout=5)
        try:
            connection.execute("PRAGMA secure_delete = ON")  # overwrite deleted rows
            with connection:
                for statement in SCHEMA:
                    connection.execute(statement)
                yield connection
        finally:
            connection.close()

    def load_session(self, user_id: str, session_id: str) -> SessionState:
        """Return the saved state, or a fresh one."""
        with self._connect() as db:
            row = db.execute(
                "SELECT state FROM sessions WHERE user_id = ? AND session_id = ?",
                (user_id, session_id)).fetchone()
        if row is None:
            return SessionState(session_id=session_id, user_id=user_id)
        return SessionState.model_validate_json(row[0])

    def save_session(self, state: SessionState) -> None:
        with self._connect() as db:
            db.execute(
                """INSERT INTO sessions (user_id, session_id, state, updated_at)
                   VALUES (?, ?, ?, ?)
                   ON CONFLICT (user_id, session_id)
                   DO UPDATE SET state = excluded.state, updated_at = excluded.updated_at""",
                (state.user_id, state.session_id, state.model_dump_json(), _now()))

    def add_turn(self, user_id: str, session_id: str, turn: Turn) -> None:
        with self._connect() as db:
            db.execute(
                "INSERT INTO turns (user_id, session_id, role, text, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (user_id, session_id, turn.role, turn.text, _now()))

    def recent_turns(self, user_id: str, session_id: str,
                     limit: int = config.RECENT_TURNS) -> list[Turn]:
        """Return the last `limit` turns, oldest first."""
        if limit <= 0:
            return []
        with self._connect() as db:
            rows = db.execute(
                "SELECT role, text FROM turns WHERE user_id = ? AND session_id = ? "
                "ORDER BY id DESC LIMIT ?",
                (user_id, session_id, limit)).fetchall()
        return [Turn(role=role, text=text) for role, text in reversed(rows)]

    def save_incident(self, incident: Incident) -> None:
        """Insert, or update the incident for this session and category.

        An update keeps the original creation time.
        """
        with self._connect() as db:
            key = (incident.user_id, incident.session_id, incident.category.value)
            row = db.execute(
                "SELECT created_at FROM incidents "
                "WHERE user_id = ? AND session_id = ? AND category = ?", key).fetchone()
            created_at = row[0] if row else incident.created_at or _now()
            stored = incident.model_copy(update={"created_at": created_at})
            db.execute(
                """INSERT INTO incidents (user_id, session_id, category, data, created_at)
                   VALUES (?, ?, ?, ?, ?)
                   ON CONFLICT (user_id, session_id, category)
                   DO UPDATE SET data = excluded.data""",
                (*key, stored.model_dump_json(), created_at))

    def find_incidents(self, user_id: str, category: Category | None = None) -> list[Incident]:
        """Return this user's past incidents, newest first."""
        query = "SELECT data FROM incidents WHERE user_id = ?"
        values = [user_id]
        if category is not None:
            query += " AND category = ?"
            values.append(category.value)
        query += " ORDER BY created_at DESC, rowid DESC"
        with self._connect() as db:
            rows = db.execute(query, values).fetchall()
        return [Incident.model_validate_json(row[0]) for row in rows]

    def forget_user(self, user_id: str) -> None:
        """Delete every record belonging to the user, in one transaction."""
        with self._connect() as db:
            for table in ("sessions", "turns", "incidents"):  # fixed names, not input
                db.execute(f"DELETE FROM {table} WHERE user_id = ?", (user_id,))
