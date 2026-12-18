"""Study integration/error tests. Provider replies are simulated; no paid API calls."""

import copy
import json
import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx

from backend import database, llm
from backend.main import app
from backend.routes.study import SAMPLES, _load_note, validate_study


def material(content):
    excerpt = next(line for line in content.splitlines() if len(line) >= 30)
    return {
        "summary": "A summary based on the selected note.",
        "key_concepts": [{"term": f"Concept {i}", "explanation": "An explanation from the note."} for i in range(3)],
        "flashcards": [{"question": f"What does concept {i} mean?", "answer": "An answer from the note.", "source_excerpt": excerpt} for i in range(8)],
    }


class StudyTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.environment = patch.dict(os.environ, {
            "DATABASE_PATH": str(Path(self.temp.name) / "notes.sqlite3"),
            "LLM_API_KEY": "test-secret-never-show",
            "LLM_MODEL": "test-primary",
            "LLM_BASE_URL": "https://primary.example/v1",
        }, clear=True)
        self.environment.start()
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")

    async def asyncTearDown(self):
        await self.client.aclose()
        self.environment.stop()
        self.temp.cleanup()

    async def generate(self, note_id="sample:computer-networks"):
        return await self.client.post("/api/study/generate", json={"note_id": note_id})

    async def test_all_three_samples_generate(self):
        listing = await self.client.get("/api/study/samples")
        self.assertEqual(listing.status_code, 200)
        self.assertEqual({item["id"] for item in listing.json()}, set(SAMPLES))
        for note_id in SAMPLES:
            with self.subTest(note_id=note_id):
                payload = material(_load_note(note_id)["content"])
                with patch("backend.llm._request", AsyncMock(return_value=json.dumps(payload))) as provider:
                    response = await self.generate(note_id)
                self.assertEqual(response.status_code, 200, response.text)
                self.assertEqual(response.json()["note_id"], note_id)
                self.assertEqual(len(response.json()["flashcards"]), 8)
                self.assertEqual(provider.await_count, 1)

    async def test_missing_or_invalid_note_never_calls_provider(self):
        with patch("backend.llm._request", AsyncMock()) as provider:
            for note_id in ["unknown", "sample:../../.env", "' OR 1=1 --"]:
                self.assertEqual((await self.generate(note_id)).status_code, 404)
            for payload in [{}, {"note_id": " "}, {"note_id": 12}, {"note_id": "a", "content": "injected"}]:
                response = await self.client.post("/api/study/generate", json=payload)
                self.assertEqual(response.status_code, 422)
            provider.assert_not_called()
        self.assertFalse(Path(os.environ["DATABASE_PATH"]).exists())

    async def test_saved_note_read_and_regenerate_after_reopening_store(self):
        content = _load_note("sample:dbms")["content"]
        with closing(sqlite3.connect(os.environ["DATABASE_PATH"])) as connection:
            connection.execute("CREATE TABLE notes (id TEXT PRIMARY KEY, title TEXT, subject TEXT, content TEXT)")
            connection.execute("INSERT INTO notes VALUES (?, ?, ?, ?)", ("saved-note", "My DBMS note", "DBMS", content))
            connection.commit()
        with patch("backend.llm._request", AsyncMock(return_value=json.dumps(material(content)))):
            first = await self.generate("saved-note")
            second = await self.generate("saved-note")
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json(), second.json())
        self.assertEqual(first.json()["note_title"], "My DBMS note")
        self.assertIsNone(database.get_note("' OR 1=1 --"))

    async def test_uninitialized_storage_returns_clear_error(self):
        with closing(sqlite3.connect(os.environ["DATABASE_PATH"])):
            pass
        response = await self.generate("saved-note")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["detail"]["code"], "storage_unavailable")

    async def test_note_length_limits(self):
        with patch("backend.llm._request", AsyncMock()) as provider:
            for content in ["", "short", "x" * 60_001]:
                with patch("backend.database.get_note", return_value={"content": content, "title": "Test"}):
                    self.assertEqual((await self.generate("saved")).status_code, 422)
            provider.assert_not_called()

    async def test_malformed_json_retries_then_recovers(self):
        payload = material(_load_note("sample:computer-networks")["content"])
        with patch("backend.llm._request", AsyncMock(side_effect=["not json", json.dumps(payload)])) as provider:
            response = await self.generate()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(provider.await_count, 2)

    async def test_invalid_content_is_bounded_and_rejected(self):
        base = material(_load_note("sample:computer-networks")["content"])
        invalid = []
        for field, value in [("flashcards", base["flashcards"][:7]), ("summary", " "), ("key_concepts", [])]:
            payload = copy.deepcopy(base)
            payload[field] = value
            invalid.append(payload)
        duplicate = copy.deepcopy(base)
        duplicate["flashcards"][1]["question"] = duplicate["flashcards"][0]["question"]
        invalid.append(duplicate)
        ungrounded = copy.deepcopy(base)
        ungrounded["flashcards"][0]["source_excerpt"] = "This invented excerpt does not exist in the note."
        invalid.append(ungrounded)
        for payload in invalid:
            with self.subTest(payload=payload), patch("backend.llm._request", AsyncMock(return_value=json.dumps(payload))) as provider:
                response = await self.generate()
                self.assertEqual(response.status_code, 502)
                self.assertEqual(response.json()["detail"]["code"], "invalid_ai_output")
                self.assertEqual(provider.await_count, 2)
                self.assertNotIn("source_excerpt", response.text)

    async def test_timeout_rate_limit_and_auth_errors_are_sanitized(self):
        request = httpx.Request("POST", "https://primary.example/v1/chat/completions")
        errors = [
            (httpx.ReadTimeout("test-secret-never-show"), 504, 2),
            (httpx.ConnectError("test-secret-never-show"), 502, 2),
            (httpx.HTTPStatusError("test-secret-never-show", request=request, response=httpx.Response(429, request=request)), 429, 1),
            (httpx.HTTPStatusError("test-secret-never-show", request=request, response=httpx.Response(401, request=request)), 503, 1),
        ]
        for error, status, attempts in errors:
            with self.subTest(error=type(error)), patch("backend.llm._request", AsyncMock(side_effect=error)) as provider:
                response = await self.generate()
                self.assertEqual(response.status_code, status)
                self.assertEqual(provider.await_count, attempts)
                self.assertNotIn("test-secret-never-show", response.text)

    async def test_fallback_after_primary_validation_failure(self):
        os.environ.update(BACKUP_LLM_API_KEY="backup-test-key", BACKUP_LLM_MODEL="backup-model", BACKUP_LLM_BASE_URL="https://backup.example/v1")
        payload = material(_load_note("sample:computer-networks")["content"])
        with patch("backend.llm._request", AsyncMock(side_effect=["bad", "bad", json.dumps(payload)])) as provider:
            response = await self.generate()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(provider.await_count, 3)
        self.assertEqual(provider.await_args_list[-1].args[1].model, "backup-model")

    async def test_missing_and_invalid_provider_config(self):
        with patch("backend.llm._request", AsyncMock()) as provider:
            for url in ["http://insecure.example/v1", "https://[bad", "https://host:invalid/v1"]:
                os.environ["LLM_BASE_URL"] = url
                self.assertEqual((await self.generate()).status_code, 503)
            del os.environ["LLM_API_KEY"]
            response = await self.generate()
            self.assertEqual(response.status_code, 503)
            self.assertEqual(response.json()["detail"]["code"], "provider_not_configured")
            provider.assert_not_called()

    async def test_real_http_adapter_payload_and_response(self):
        async def handler(request):
            self.assertEqual(str(request.url), "https://provider.example/v1/chat/completions")
            self.assertEqual(request.headers["authorization"], "Bearer private-test-key")
            body = json.loads(request.content)
            self.assertEqual(body["model"], "test-model")
            self.assertEqual(body["response_format"], {"type": "json_object"})
            return httpx.Response(200, json={"choices": [{"message": {"content": '{"ok":true}'}}]})
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            text = await llm._request(client, llm.Provider("https://provider.example/v1", "test-model", "private-test-key"), [{"role": "user", "content": "Return JSON"}])
        self.assertEqual(llm._parse(text), {"ok": True})

    async def test_provider_size_limit(self):
        async with httpx.AsyncClient(transport=httpx.MockTransport(lambda request: httpx.Response(200, content=b'x' * 100))) as client:
            with patch("backend.llm.MAX_RESPONSE_BYTES", 50), self.assertRaises(ValueError):
                await llm._request(client, llm.Provider("https://provider.example", "model", "key"), [])

    def test_grounding_tolerates_whitespace_and_json_fence(self):
        content = _load_note("sample:computer-networks")["content"]
        payload = material(content)
        payload["flashcards"][0]["source_excerpt"] = payload["flashcards"][0]["source_excerpt"].replace(" ", "\n")
        validate_study(payload, content)
        self.assertEqual(llm._parse('```json\n{"ok": true}\n```'), {"ok": True})


if __name__ == "__main__":
    unittest.main()
