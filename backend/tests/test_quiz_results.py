"""Exercise the merged quiz-to-results flow without a live AI provider."""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx

from backend.main import app
from backend.results import store
from backend.routes.study import SAMPLES, _load_note


class QuizResultsTests(unittest.IsolatedAsyncioTestCase):
    async def test_sample_quizzes_save_scores_and_source_notes(self):
        with tempfile.TemporaryDirectory() as folder:
            db = str(Path(folder) / "integration.sqlite3")
            with patch.dict(os.environ, {
                "DATABASE_PATH": db,
                "LLM_API_KEY": "test-only",
                "LLM_MODEL": "test",
                "LLM_BASE_URL": "https://test.example/v1",
            }), patch.object(store, "DB_PATH", db):
                store.init_tables()
                async with httpx.AsyncClient(
                    transport=httpx.ASGITransport(app=app), base_url="http://test"
                ) as client:
                    for note_id in SAMPLES:
                        with self.subTest(note_id=note_id):
                            note = _load_note(note_id)
                            excerpt = next(line for line in note["content"].splitlines() if len(line) >= 30)
                            payload = {"questions": [{
                                "type": "mcq", "topic": "Sample topic",
                                "question": f"Question {i}", "options": ["A", "B", "C", "D"],
                                "answer": "A", "explanation": "Explanation", "source_excerpt": excerpt,
                            } for i in range(5)]}
                            with patch("backend.llm._request", AsyncMock(return_value=json.dumps(payload))):
                                response = await client.post("/api/quizzes/generate", json={
                                    "note_id": note_id, "count": 5, "difficulty": "medium", "type": "mcq",
                                })
                            self.assertEqual(response.status_code, 200, response.text)
                            quiz = response.json()
                            self.assertTrue(all("answer" not in q for q in quiz["questions"]))
                            response = await client.post("/api/attempts", json={
                                "quiz_id": quiz["quiz_id"],
                                "answers": [{"question_id": q["id"], "selected": selected}
                                            for q, selected in zip(quiz["questions"], ["A", "B", None, "A", "A"])],
                            })
                            self.assertEqual(response.status_code, 201, response.text)
                            result = response.json()
                            self.assertEqual((result["score"], result["total"], result["attempted"]), (3, 5, 4))
                            self.assertTrue(result["note_available"])
                            self.assertEqual(result["note_title"], note["title"])
                            self.assertEqual(store.get_attempt(result["id"])["note_text"], note["content"])
                            saved = await client.get("/api/attempts/" + result["id"])
                            self.assertEqual(saved.status_code, 200)
                            self.assertEqual(saved.json(), result)
