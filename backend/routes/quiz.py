"""Quiz generation. Integration contract is documented in frontend/src/quiz/README.md."""
import json
import os
import sqlite3
import uuid
from contextlib import closing
from typing import Literal
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator
from starlette.concurrency import run_in_threadpool

router = APIRouter(prefix='/api/quizzes', tags=['quizzes'])

class QuizRequest(BaseModel):
    note_id: str = Field(min_length=1, max_length=100)
    count: int = Field(ge=5, le=10)
    difficulty: Literal['easy', 'medium', 'hard']
    type: Literal['mcq', 'true_false']

class Question(BaseModel):
    type: Literal['mcq', 'true_false']
    topic: str = Field(min_length=1, max_length=200)
    question: str = Field(min_length=1, max_length=2000)
    options: list[str]
    answer: str = Field(min_length=1)
    explanation: str = Field(min_length=1, max_length=3000)
    source_excerpt: str = Field(min_length=5, max_length=1000)

    @field_validator('topic', 'question', 'answer', 'explanation', 'source_excerpt')
    @classmethod
    def clean_text(cls, value):
        value = value.strip()
        if not value:
            raise ValueError('Text must not be empty')
        return value

    @model_validator(mode='after')
    def validate_options(self):
        self.options = [option.strip() for option in self.options]
        expected = 4 if self.type == 'mcq' else 2
        if len(self.options) != expected or any(not o for o in self.options) or len(set(self.options)) != expected or self.answer not in self.options:
            raise ValueError('Invalid options or answer')
        if self.type == 'true_false' and set(self.options) != {'True', 'False'}:
            raise ValueError('True/false options must be True and False')
        return self

class QuizOutput(BaseModel):
    questions: list[Question]

def database_path():
    return os.environ.get('DATABASE_PATH', 'studybuddy.sqlite3')

def selected_note(note_id):
    # Santosh's notes storage must provide a notes table with id and content.
    try:
        with closing(sqlite3.connect(database_path())) as db:
            row = db.execute('SELECT content FROM notes WHERE id = ?', (note_id,)).fetchone()
    except sqlite3.OperationalError as exc:
        raise HTTPException(503, 'Notes storage is not ready. Coordinate with the notes module.') from exc
    if not row or not isinstance(row[0], str) or not row[0].strip():
        raise HTTPException(404, 'Selected note not found or empty.')
    return row[0]

def providers():
    urls = {'groq': 'https://api.groq.com/openai/v1/chat/completions', 'gemini': 'https://generativelanguage.googleapis.com/v1beta/openai/chat/completions'}
    configured = []
    for prefix in ('LLM', 'BACKUP_LLM'):
        name = os.getenv(prefix + '_PROVIDER', '').strip().lower()
        key, model = os.getenv(prefix + '_API_KEY', ''), os.getenv(prefix + '_MODEL', '')
        if name in urls and key and model and not key.startswith('replace_'):
            configured.append((urls[name], key, model))
    if not configured:
        if os.getenv('GROQ_API_KEY'):
            configured.append((urls['groq'], os.environ['GROQ_API_KEY'], os.getenv('GROQ_MODEL', 'openai/gpt-oss-20b')))
        if os.getenv('GEMINI_API_KEY'):
            configured.append((urls['gemini'], os.environ['GEMINI_API_KEY'], os.getenv('GEMINI_MODEL', 'gemini-3.8-flash')))
    return configured

def create_quiz(note, request):
    configs = providers()
    if not configs:
        raise HTTPException(503, 'No quiz AI provider configured. Check the backend .env settings.')
    prompt = (f'Create exactly {request.count} {request.difficulty} questions of type {request.type} answerable only from the notes. '
              'Return JSON {"questions":[{"type":"mcq or true_false","topic":"...","question":"...","options":["..."],"answer":"...","explanation":"...","source_excerpt":"exact verbatim excerpt from notes"}]}. '
              'MCQ needs four distinct options. True/false options must be True and False. The answer must exactly match an option. Notes:\n' + note)
    for url, key, model in configs:
        payload = json.dumps({'model': model, 'messages': [{'role': 'user', 'content': prompt}]}).encode()
        http_request = Request(url, data=payload, headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
        try:
            with urlopen(http_request, timeout=25) as response:
                raw = json.load(response)['choices'][0]['message']['content'].strip()
            if raw.startswith('```'):
                raw = raw.split('\n', 1)[1].rsplit('```', 1)[0].strip()
            quiz = QuizOutput.model_validate_json(raw)
            if len(quiz.questions) != request.count or any(q.type != request.type for q in quiz.questions):
                raise ValueError('Wrong question count or type')
            normalized_note = ' '.join(note.split()).casefold()
            if any(' '.join(q.source_excerpt.split()).casefold() not in normalized_note for q in quiz.questions):
                raise ValueError('Question source not found in notes')
            return quiz.questions
        except (HTTPError, URLError, TimeoutError, ValueError, ValidationError, KeyError, IndexError, TypeError):
            continue
    raise HTTPException(502, 'Quiz generation failed or returned invalid content. Please try again.')

def save_quiz(note_id, questions):
    quiz_id = str(uuid.uuid4())
    with closing(sqlite3.connect(database_path())) as db, db:
        db.execute('CREATE TABLE IF NOT EXISTS quizzes (id TEXT PRIMARY KEY, note_id TEXT NOT NULL, questions_json TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)')
        db.execute('INSERT INTO quizzes (id, note_id, questions_json) VALUES (?, ?, ?)', (quiz_id, note_id, json.dumps([q.model_dump() for q in questions])))
    return quiz_id

@router.post('/generate')
async def generate_quiz(request: QuizRequest):
    note = selected_note(request.note_id)
    questions = await run_in_threadpool(create_quiz, note, request)
    quiz_id = save_quiz(request.note_id, questions)
    return {'quiz_id': quiz_id, 'note_id': request.note_id, 'questions': [
        {'id': index, 'type': q.type, 'topic': q.topic, 'question': q.question, 'options': q.options}
        for index, q in enumerate(questions)]}
