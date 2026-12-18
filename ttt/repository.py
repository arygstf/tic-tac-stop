"""Database component. The server only knows the MatchRepository interface,
so SQLite could be swapped for something else without touching the server."""

import sqlite3
from abc import ABC, abstractmethod
from contextlib import closing
from datetime import datetime


class MatchRepository(ABC):
    @abstractmethod
    def save(self, player_x, player_o, winner, reason):
        """Store one finished match. winner is a player's name, or "draw"."""

    @abstractmethod
    def recent(self, limit=10):
        """Return the newest matches first, as a list of dicts."""


class SqliteMatchRepository(MatchRepository):
    def __init__(self, path):
        self.path = path
        with closing(self._connect()) as db, db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS matches (
                    id        INTEGER PRIMARY KEY AUTOINCREMENT,
                    player_x  TEXT NOT NULL,
                    player_o  TEXT NOT NULL,
                    winner    TEXT NOT NULL,
                    reason    TEXT NOT NULL,
                    played_at TEXT NOT NULL
                )""")

    def _connect(self):
        # A new connection per operation: SQLite connections should not be
        # shared between threads.
        return sqlite3.connect(self.path, timeout=5)

    def save(self, player_x, player_o, winner, reason):
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        with closing(self._connect()) as db, db:
            db.execute(
                "INSERT INTO matches (player_x, player_o, winner, reason, played_at) "
                "VALUES (?, ?, ?, ?, ?)", (player_x, player_o, winner, reason, now))

    def recent(self, limit=10):
        with closing(self._connect()) as db:
            db.row_factory = sqlite3.Row
            rows = db.execute(
                "SELECT player_x, player_o, winner, reason, played_at FROM matches "
                "ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [dict(row) for row in rows]
