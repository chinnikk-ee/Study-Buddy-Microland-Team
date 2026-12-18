"""Results API (Anamika).

POST /api/attempts                                score a finished quiz and save it
GET  /api/attempts/{id}                           marks, topics, questions, saved AI replies
POST /api/attempts/{id}/questions/{qid}/mistake   compare the wrong and the correct answer
POST /api/attempts/{id}/questions/{qid}/ask       answer the student's own question

Use "latest" as the id to get the newest attempt.
"""

from datetime import datetime
from uuid import uuid4

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from backend.results.ai import answer_query, explain_mistake
from backend.results.scoring import grade, topic_scores, totals
from backend.results.shared import ResultsError, get_note, get_quiz
from backend.results.store import (
    get_attempt, init_tables, link_reply, replies_for_attempt, save_attempt,
)

MAX_QUERY = 300

router = APIRouter(prefix="/api/attempts", tags=["attempts"])
init_tables()


class Answer(BaseModel):
    question_id: str | int
    selected: str | None = None  # None = skipped, or the timer ran out


class Submission(BaseModel):
    """Only the student's choices. Marks and correct answers never come from the browser."""

    quiz_id: str | int
    answers: list[Answer]


class AiRequest(BaseModel):
    query: str = ""
    test_bad_reply: bool = False


def load_attempt(attempt_id):
    attempt = get_attempt(attempt_id)
    if attempt is None:
        raise HTTPException(404, "No results yet. Take a quiz first.")
    return attempt


def load_question(attempt, question_id):
    for row in grade(attempt["questions"], attempt["answers"]):
        if row["id"] == question_id:
            return row
    raise HTTPException(404, "This question isn't in the attempt.")


@router.post("", status_code=201)
def create_attempt(body: Submission):
    try:
        quiz = get_quiz(body.quiz_id)
        if quiz is None:
            raise HTTPException(404, "This quiz doesn't exist. Generate a new one.")
        note = get_note(quiz["note_id"])
    except ResultsError as error:
        raise HTTPException(error.status, error.message)

    options = {str(q["id"]): q["options"] for q in quiz["questions"]}
    seen = set()
    for answer in body.answers:
        question_id = str(answer.question_id)
        if question_id not in options or question_id in seen:
            raise HTTPException(400, "The answers don't match this quiz.")
        if answer.selected is not None and answer.selected not in options[question_id]:
            raise HTTPException(400, "One answer isn't an option of its question.")
        seen.add(question_id)

    answers = [answer.model_dump() for answer in body.answers]
    marks = totals(grade(quiz["questions"], answers))
    attempt_id = str(uuid4())
    save_attempt({
        "id": attempt_id,
        "note_id": str(quiz["note_id"]),
        "created_at": datetime.now().isoformat(timespec="milliseconds"),
        "score": marks["score"],
        "total": marks["total"],
        "questions": quiz["questions"],  # a copy, so results never change later
        "answers": answers,
        "note_title": note["title"] if note else "Deleted note",
        "note_text": note["content"] if note else "",
    })
    return get_results(attempt_id)


@router.get("/{attempt_id}")
def get_results(attempt_id: str):
    attempt = load_attempt(attempt_id)
    rows = grade(attempt["questions"], attempt["answers"])
    saved = replies_for_attempt(attempt["id"])
    for row in rows:
        row.update(saved.get(row["id"], {"mistake": None, "queries": []}))
    return {
        "id": attempt["id"],
        "note_id": attempt["note_id"],
        "created_at": attempt["created_at"],
        "note_title": attempt["note_title"],
        "note_available": bool(attempt["note_text"]),
        **totals(rows),
        "topics": topic_scores(rows),
        "questions": rows,
    }


def ask_about(attempt, row, kind, query, body):
    """Get an AI reply and remember that it belongs to this question."""
    note = attempt["note_text"]
    if not note:
        raise HTTPException(410, "The note for this quiz was deleted, so the AI can't check it.")
    try:
        if kind == "mistake":
            key, reply, from_cache = explain_mistake(note, row, body.test_bad_reply)
        else:
            key, reply, from_cache = answer_query(note, row, query, body.test_bad_reply)
    except ResultsError as error:
        raise HTTPException(error.status, error.message)
    if reply.get("on_topic") is False:
        raise HTTPException(400, "Ask about this question only.")
    link_reply(attempt["id"], row["id"], kind, key, query)
    return {"query": query, **reply, "from_cache": from_cache}


@router.post("/{attempt_id}/questions/{question_id}/mistake")
def check_mistake(attempt_id: str, question_id: str, body: AiRequest):
    attempt = load_attempt(attempt_id)
    row = load_question(attempt, question_id)
    if row["status"] != "wrong":  # nothing to compare, so don't call the AI
        raise HTTPException(400, "There is no mistake to check in this question.")
    return ask_about(attempt, row, "mistake", "", body)


@router.post("/{attempt_id}/questions/{question_id}/ask")
def ask_question(attempt_id: str, question_id: str, body: AiRequest):
    query = " ".join(body.query.split())  # remove extra spaces and new lines
    if not query:
        raise HTTPException(400, "Type your question first.")
    if len(query) > MAX_QUERY:
        raise HTTPException(400, f"Keep your question to {MAX_QUERY} characters or fewer.")
    attempt = load_attempt(attempt_id)
    return ask_about(attempt, load_question(attempt, question_id), "query", query, body)
