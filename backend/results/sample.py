"""Test data for Results, for use until Quiz can send real answers.

python -m backend.results.sample          add one sample attempt
python -m backend.results.sample --clear  remove it (do this before the demo)

These questions were typed by hand. They are not AI output.
"""

import sys
from pathlib import Path

from backend.results.scoring import grade, totals
from backend.results.store import connect, init_tables, save_attempt

NOTE_FILE = Path(__file__).parents[2] / "data" / "notes_computer_networks.md"

QUESTIONS = [
    {
        "id": "q1", "type": "mcq", "topic": "TCP vs UDP",
        "question": "Which protocol guarantees in-order delivery?",
        "options": ["UDP", "TCP", "DNS", "IP"], "answer": "TCP",
        "explanation": "TCP uses sequence numbers, acknowledgements and retransmission.",
    },
    {
        "id": "q2", "type": "true_false", "topic": "Ports and DNS",
        "question": "HTTPS uses port 443 by default.",
        "options": ["True", "False"], "answer": "True",
        "explanation": "80 is HTTP and 443 is HTTPS.",
    },
    {
        "id": "q3", "type": "mcq", "topic": "TCP vs UDP",
        "question": "How large is a UDP header?",
        "options": ["8 bytes", "20 bytes", "32 bytes", "60 bytes"], "answer": "8 bytes",
        "explanation": "A UDP header is 8 bytes. A TCP header is 20 to 60 bytes.",
    },
    {
        "id": "q4", "type": "mcq", "topic": "IP addressing",
        "question": "How many usable host addresses does 10.0.0.0/24 have?",
        "options": ["128", "254", "255", "256"], "answer": "254",
        "explanation": "A /24 leaves 256 addresses, and 254 of them are usable hosts.",
    },
    {
        "id": "q5", "type": "mcq", "topic": "Flow and congestion control",
        "question": "What does slow start do to the congestion window each round trip?",
        "options": ["Doubles it", "Halves it", "Adds one", "Keeps it the same"],
        "answer": "Doubles it",
        "explanation": "Slow start doubles the window each round trip until it reaches a threshold.",
    },
]

# q1 and q4 are wrong, q5 was skipped
ANSWERS = [
    {"question_id": "q1", "selected": "UDP"},
    {"question_id": "q2", "selected": "True"},
    {"question_id": "q3", "selected": "8 bytes"},
    {"question_id": "q4", "selected": "256"},
    {"question_id": "q5", "selected": None},
]


def add():
    marks = totals(grade(QUESTIONS, ANSWERS))
    save_attempt({
        "id": "sample-attempt", "note_id": "sample-note", "created_at": "2026-12-18T11:00:00",
        "score": marks["score"], "total": marks["total"],
        "questions": QUESTIONS, "answers": ANSWERS,
        "note_title": "Transport Layer and IP Basics",
        "note_text": NOTE_FILE.read_text(encoding="utf-8"),
    })
    print("Sample added. Open http://127.0.0.1:8000/api/attempts/sample-attempt")


def clear():
    with connect() as db:
        db.execute("DELETE FROM attempts WHERE id = 'sample-attempt'")
        db.execute("DELETE FROM question_replies WHERE attempt_id = 'sample-attempt'")
        db.execute("DELETE FROM ai_replies WHERE key NOT IN (SELECT key FROM question_replies)")
    print("Sample removed.")


if __name__ == "__main__":
    init_tables()
    clear() if "--clear" in sys.argv else add()
