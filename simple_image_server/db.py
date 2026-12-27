"""Async SQLite access for the `images` table."""

from typing import Optional

import aiosqlite
from decouple import config

DB_PATH = config("DB_PATH")

SCHEMA = """
CREATE TABLE IF NOT EXISTS images (
    filename TEXT PRIMARY KEY,
    filepath TEXT NOT NULL,
    md5 VARCHAR(32) NOT NULL
)
"""


async def init_db(db_path: str = DB_PATH) -> None:
    async with aiosqlite.connect(db_path) as db:
        await db.execute(SCHEMA)
        await db.commit()


async def add_image(
    filename: str, filepath: str, md5: str, db_path: str = DB_PATH
) -> None:
    async with aiosqlite.connect(db_path) as db:
        await db.execute(
            "INSERT INTO images (filename, filepath, md5) VALUES (?, ?, ?)",
            (filename, filepath, md5),
        )
        await db.commit()


async def get_filepath(filename: str, db_path: str = DB_PATH) -> Optional[str]:
    async with aiosqlite.connect(db_path) as db:
        async with db.execute(
            "SELECT filepath FROM images WHERE filename = ?", (filename,)
        ) as cursor:
            row = await cursor.fetchone()
    return row[0] if row else None
