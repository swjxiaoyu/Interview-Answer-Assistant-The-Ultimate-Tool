"""历史记录：SQLite 存储 + 截图归档。"""

from __future__ import annotations

import shutil
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

from app.core.paths import app_root
from app.core.screenshot import SCREENSHOT_DIR

HISTORY_DIR = SCREENSHOT_DIR / "history"
DEFAULT_DB_PATH = app_root() / "history.db"

_COLUMNS = [
    "id",
    "ts",
    "vision_config",
    "thinking_config",
    "image_path",
    "vision_text",
    "reasoning",
    "answer",
]


class HistoryManager:
    def __init__(self, db_path=None):
        self.db_path = Path(db_path) if db_path else DEFAULT_DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.db_path))
        self._conn.execute(
            """CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT NOT NULL,
                vision_config TEXT,
                thinking_config TEXT,
                image_path TEXT,
                vision_text TEXT,
                reasoning TEXT,
                answer TEXT
            )"""
        )
        self._conn.commit()

    def add(
        self,
        *,
        vision_config: str,
        thinking_config: str,
        source_image: Optional[str],
        vision_text: str,
        reasoning: str,
        answer: str,
    ) -> int:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        image_path = ""
        if source_image and Path(source_image).exists():
            HISTORY_DIR.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            target = HISTORY_DIR / f"{stamp}.png"
            shutil.copy2(source_image, target)
            image_path = str(target)
        cursor = self._conn.execute(
            """INSERT INTO history
               (ts, vision_config, thinking_config, image_path, vision_text, reasoning, answer)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                timestamp,
                vision_config,
                thinking_config,
                image_path,
                vision_text,
                reasoning,
                answer,
            ),
        )
        self._conn.commit()
        return cursor.lastrowid

    def list(self) -> list[dict]:
        rows = self._conn.execute(
            f"SELECT {', '.join(_COLUMNS)} FROM history ORDER BY id DESC"
        ).fetchall()
        return [dict(zip(_COLUMNS, row)) for row in rows]

    def get(self, record_id: int) -> Optional[dict]:
        rows = self._conn.execute(
            f"SELECT {', '.join(_COLUMNS)} FROM history WHERE id = ?", (record_id,)
        ).fetchall()
        return dict(zip(_COLUMNS, rows[0])) if rows else None

    def delete(self, record_id: int) -> bool:
        cursor = self._conn.execute("DELETE FROM history WHERE id = ?", (record_id,))
        self._conn.commit()
        return cursor.rowcount > 0

    def clear(self) -> int:
        cursor = self._conn.execute("DELETE FROM history")
        self._conn.commit()
        return cursor.rowcount
