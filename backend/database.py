"""Read interface for Study. Santosh owns note writes and schema initialization."""

import os
import sqlite3
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class StorageUnavailable(Exception):
    """The notes store is unavailable or has not been initialized."""


def get_note(note_id: str) -> dict | None:
    """Read notes(id, title, subject, content); never create or migrate a database."""
    path = Path(os.getenv("DATABASE_PATH", "studybuddy.sqlite3"))
    if not path.is_absolute():
        path = ROOT / path
    if not path.is_file():
        return None
    try:
        connection = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=2)
        try:
            connection.row_factory = sqlite3.Row
            row = connection.execute(
                "SELECT id, title, subject, content FROM notes WHERE id = ?", (note_id,)
            ).fetchone()
            return dict(row) if row else None
        finally:
            connection.close()
    except sqlite3.Error as exc:
        raise StorageUnavailable("Notes storage is not ready. Try a sample note.") from exc


def get_quiz(quiz_id: str) -> dict | None:
    """Read the quiz snapshot saved by the quiz route for Results scoring."""
    import json
    path = Path(os.getenv("DATABASE_PATH", "studybuddy.sqlite3"))
    if not path.is_absolute():
        path = ROOT / path
    if not path.is_file():
        return None
    try:
        with closing(sqlite3.connect(path)) as db:
            row = db.execute("SELECT note_id, questions_json FROM quizzes WHERE id = ?", (str(quiz_id),)).fetchone()
            return {"note_id": row[0], "questions": json.loads(row[1])} if row else None
    except sqlite3.Error as exc:
        raise StorageUnavailable("Quiz storage is not ready.") from exc
