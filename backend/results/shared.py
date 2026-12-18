"""The only file that touches teammates' code. If a name changes, edit it here.

Needed in backend/database.py:
  get_note(note_id) -> {"title": ..., "content": ...} or None      (Santosh)
  get_quiz(quiz_id) -> {"note_id": ..., "questions": [...]} or None (Ranjeet)
"""

import json
import os
import urllib.error
import urllib.request
from pathlib import Path

from backend import database

DB_PATH = getattr(database, "DB_PATH", None) or Path(__file__).parents[2] / "studybuddy.db"
GEMINI_URL = os.getenv("GEMINI_BASE_URL", "https://generativelanguage.googleapis.com")
TIMEOUT_SECONDS = 30


class ResultsError(Exception):
    """status is the HTTP code, message is what the student sees."""

    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


def _from_database(name, item_id):
    function = getattr(database, name, None)
    if function is None:
        raise ResultsError(503, f"Not connected yet: backend/database.py needs {name}().")
    try:
        return function(item_id)
    except database.StorageUnavailable as exc:
        raise ResultsError(503, str(exc)) from exc


def get_note(note_id):
    # Quiz and Study also accept the supplied samples without a notes table.
    from backend.routes.study import SAMPLES, _load_note
    if note_id in SAMPLES:
        return _load_note(note_id)
    return _from_database("get_note", note_id)


def get_quiz(quiz_id):
    return _from_database("get_quiz", quiz_id)


def model_name():
    return os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite"


def call_llm(prompt):
    """Send the prompt to Gemini and return its text. The key stays on the server."""
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise ResultsError(503, "The AI key is missing. Add GEMINI_API_KEY to .env and restart.")
    request = urllib.request.Request(
        f"{GEMINI_URL}/v1beta/models/{model_name()}:generateContent",
        data=json.dumps({
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json"},
        }).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            data = json.load(response)
        parts = data["candidates"][0]["content"]["parts"]
        return "".join(part.get("text", "") for part in parts if not part.get("thought"))
    except urllib.error.HTTPError as error:
        reason = error.read().decode("utf-8", "replace")
        print("Gemini error:", error.code, reason[:300])  # full reason in the terminal
        if error.code == 429:
            raise ResultsError(429, "The AI limit is used up. Wait a minute, then try again.")
        if "API key" in reason:
            raise ResultsError(502, "The AI key was rejected. Check GEMINI_API_KEY in .env.")
        raise ResultsError(502, "The AI service had a problem. Try again.")
    except TimeoutError:
        raise ResultsError(504, "The AI took too long to reply. Try again.")
    except (OSError, ValueError):
        raise ResultsError(502, "Couldn't reach the AI. Check your internet, then try again.")
    except (KeyError, IndexError):
        return ""  # no text in the reply, so the checks reject it
