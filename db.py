"""Async SQLite access for the `images` table."""
import os
from typing import Optional

import aiosqlite

DB_PATH = os.environ.get("IMAGES_DB", "images.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS images (
    filename TEXT PRIMARY KEY,
    filepath TEXT NOT NULL
)
"""


async def init_db(db_path: str = DB_PATH) -> None:
    async with aiosqlite.connect(db_path) as db:
        await db.execute(SCHEMA)
        await db.commit()


async def add_image(filename: str, filepath: str, db_path: str = DB_PATH) -> None:
    async with aiosqlite.connect(db_path) as db:
        await db.execute(
            "INSERT INTO images (filename, filepath) VALUES (?, ?)",
            (filename, filepath),
        )
        await db.commit()


async def get_filepath(filename: str, db_path: str = DB_PATH) -> Optional[str]:
    async with aiosqlite.connect(db_path) as db:
        async with db.execute(
            "SELECT filepath FROM images WHERE filename = ?", (filename,)
        ) as cursor:
            row = await cursor.fetchone()
    return row[0] if row else None
