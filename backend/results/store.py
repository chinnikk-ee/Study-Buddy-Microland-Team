"""Saves attempts and AI replies in SQLite, so everything is still there after a refresh.

attempts          one row per finished quiz, with a copy of its questions and note
ai_replies        hash key -> reply (one row per different prompt)
question_replies  which replies belong to which question of which attempt
"""

import json
import sqlite3
from contextlib import contextmanager

from backend.results.shared import DB_PATH


@contextmanager
def connect():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    try:
        yield db
        db.commit()
    finally:
        db.close()


def init_tables():
    with connect() as db:
        db.execute(
            """CREATE TABLE IF NOT EXISTS attempts (
                   id TEXT PRIMARY KEY, note_id TEXT, created_at TEXT, score INTEGER, total INTEGER,
                   questions TEXT, answers TEXT, note_title TEXT, note_text TEXT)"""
        )
        db.execute(
            "CREATE TABLE IF NOT EXISTS ai_replies (key TEXT PRIMARY KEY, reply TEXT NOT NULL)"
        )
        db.execute(
            """CREATE TABLE IF NOT EXISTS question_replies (
                   attempt_id TEXT, question_id TEXT, kind TEXT, query TEXT, key TEXT,
                   UNIQUE (attempt_id, question_id, kind, query, key))"""
        )


def save_attempt(attempt):
    row = {
        **attempt,
        "questions": json.dumps(attempt["questions"]),
        "answers": json.dumps(attempt["answers"]),
    }
    with connect() as db:
        db.execute(
            """INSERT OR REPLACE INTO attempts (id, note_id, created_at, score, total,
                                                questions, answers, note_title, note_text)
               VALUES (:id, :note_id, :created_at, :score, :total,
                       :questions, :answers, :note_title, :note_text)""",
            row,
        )


def _attempt(row):
    return {
        **dict(row),
        "questions": json.loads(row["questions"]),
        "answers": json.loads(row["answers"]),
    }


def list_attempts():
    """Every attempt, oldest first. Progress can use this for history and trends."""
    with connect() as db:
        return [_attempt(row) for row in db.execute("SELECT * FROM attempts ORDER BY created_at")]


def get_attempt(attempt_id):
    """Use "latest" for the newest attempt."""
    sql = "SELECT * FROM attempts ORDER BY created_at DESC LIMIT 1"
    values = ()
    if attempt_id != "latest":
        sql, values = "SELECT * FROM attempts WHERE id = ?", (attempt_id,)
    with connect() as db:
        row = db.execute(sql, values).fetchone()
    return _attempt(row) if row else None


def find_reply(key):
    with connect() as db:
        row = db.execute("SELECT reply FROM ai_replies WHERE key = ?", (key,)).fetchone()
    return json.loads(row["reply"]) if row else None


def save_reply(key, reply):
    with connect() as db:
        db.execute(
            "INSERT OR REPLACE INTO ai_replies (key, reply) VALUES (?, ?)",
            (key, json.dumps(reply)),
        )


def link_reply(attempt_id, question_id, kind, key, query=""):
    """kind is "mistake" or "query"."""
    with connect() as db:
        db.execute(
            """INSERT OR IGNORE INTO question_replies
                   (attempt_id, question_id, kind, query, key) VALUES (?, ?, ?, ?, ?)""",
            (attempt_id, question_id, kind, query, key),
        )


def replies_for_attempt(attempt_id):
    """Return {"q1": {"mistake": {...}, "queries": [{...}]}} for a whole attempt."""
    with connect() as db:
        rows = db.execute(
            """SELECT q.question_id, q.kind, q.query, r.reply
               FROM question_replies q JOIN ai_replies r ON r.key = q.key
               WHERE q.attempt_id = ? ORDER BY q.rowid""",
            (attempt_id,),
        ).fetchall()

    saved = {}
    for row in rows:
        entry = saved.setdefault(row["question_id"], {"mistake": None, "queries": []})
        reply = {**json.loads(row["reply"]), "from_cache": True}
        if row["kind"] == "mistake":
            entry["mistake"] = reply
        else:
            entry["queries"].append({"query": row["query"], **reply})
    return saved
