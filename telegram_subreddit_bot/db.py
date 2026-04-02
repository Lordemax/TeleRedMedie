from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import aiosqlite


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


@dataclass(slots=True)
class SavedSubreddit:
    name: str
    added_at: str


class Database:
    def __init__(self, path: Path) -> None:
        self.path = path

    async def connect(self) -> aiosqlite.Connection:
        conn = await aiosqlite.connect(self.path)
        conn.row_factory = aiosqlite.Row
        return conn

    async def initialize(self) -> None:
        db = await self.connect()
        try:
            await db.executescript(
                """
                CREATE TABLE IF NOT EXISTS subreddits (
                    name TEXT PRIMARY KEY,
                    added_at TEXT NOT NULL
                );
                """
            )
            await db.commit()
        finally:
            await db.close()

    async def add_subreddit(self, name: str) -> bool:
        db = await self.connect()
        try:
            cursor = await db.execute(
                "INSERT OR IGNORE INTO subreddits (name, added_at) VALUES (?, ?)",
                (name, utc_now_iso()),
            )
            await db.commit()
            return cursor.rowcount > 0
        finally:
            await db.close()

    async def list_subreddits(self) -> list[SavedSubreddit]:
        db = await self.connect()
        try:
            cursor = await db.execute(
                "SELECT name, added_at FROM subreddits ORDER BY name ASC"
            )
            rows = await cursor.fetchall()
            return [SavedSubreddit(name=row["name"], added_at=row["added_at"]) for row in rows]
        finally:
            await db.close()
