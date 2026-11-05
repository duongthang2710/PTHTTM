import json
import sqlite3
from ..settings import OUT


class SessionMemory:
    def __init__(self, path=None):
        self.path = path or OUT / "sessions.sqlite"
        with sqlite3.connect(self.path) as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, profile TEXT NOT NULL, messages TEXT NOT NULL)"
            )

    def load(self, session_id):
        with sqlite3.connect(self.path) as conn:
            row = conn.execute(
                "SELECT profile,messages FROM sessions WHERE id=?", (session_id,)
            ).fetchone()
        return (
            dict(profile=json.loads(row[0]), messages=json.loads(row[1]))
            if row
            else dict(profile={}, messages=[])
        )

    def save(self, session_id, profile, messages):
        with sqlite3.connect(self.path) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO sessions VALUES (?,?,?)",
                (
                    session_id,
                    json.dumps(profile, ensure_ascii=False),
                    json.dumps(messages[-12:], ensure_ascii=False),
                ),
            )

    def clear(self, session_id):
        with sqlite3.connect(self.path) as conn:
            conn.execute("DELETE FROM sessions WHERE id=?", (session_id,))
