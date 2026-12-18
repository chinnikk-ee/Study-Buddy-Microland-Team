# Study module integration

Krishna's Study implementation is provided on the feature/krishna-study branch.

## Contract

`POST /api/study/generate` accepts only `{"note_id": "saved-note-id"}`.
The response contains `note_id`, `note_title`, `summary`, `key_concepts` (3-10
objects with `term` and `explanation`) and `flashcards` (8-16 objects with
`question`, `answer`, `source_excerpt`). Responses are validated before returning.

Every flashcard question must be distinct. Every supporting excerpt must appear
in the selected note after whitespace/case normalization. This checks source
presence, not factual correctness or whether the excerpt entails the answer.
The user should still review generated material against the source.

`GET /api/study/samples` lists the three supplied examples. Their reserved IDs
are `sample:computer-networks`, `sample:dbms`, and `sample:operating-systems`.
Examples are read directly from data/ so Study works before Notes is implemented.
They are not inserted into SQLite and do not implement Santosh's Notes Library.

## Shared files changed

- database.py: a read-only `get_note(id)` interface. It reads columns `id`, `title`,
  `subject`, `content` from `notes` in DATABASE_PATH. Santosh owns initialization,
  migrations and writes; no database or table is created by Study. If the agreed
  schema differs, adapt this function while retaining its return contract.
- llm.py: reusable `generate_json(messages, validate)` helper. Other modules can
  supply their own validator; quiz generation is not implemented here.
- requirements.txt: adds httpx for asynchronous provider requests.
- .env.example: adds primary/backup base URLs and empty model/key values.
- Frontend entry point/package scripts: minimal standalone JavaScript runner.
  The component can be mounted inside the team's future app.

Study-specific Pydantic contracts are in study_models.py; the team's general
schemas.py is unchanged. This change does not modify Notes, Quiz, Results or Progress routes. Results
code from main is retained; coordinate its database path and quiz interfaces
with the corresponding owners before testing the full application flow.

## Provider configuration

Copy the root .env.example to .env once, then set `LLM_BASE_URL`, `LLM_MODEL`,
and `LLM_API_KEY`. The base URL includes `/v1` (or your provider's compatible
prefix), without `/chat/completions`. The provider must support that endpoint,
Bearer authentication and `response_format: {"type":"json_object"}`.
The default base URL is https://api.openai.com/v1; choose a model available to
your account. No model/key is preconfigured and no live generation has been verified.
Keep all keys server-side. Restart the backend after changing environment values.

Optional fallback uses `BACKUP_LLM_BASE_URL`, `BACKUP_LLM_MODEL` and
`BACKUP_LLM_API_KEY`. Leave these empty to disable it. Configure a backup only
if it is an approved destination for the same note content.

The helper makes at most two attempts per configured provider, with a 25-second
wall-clock limit per attempt. Malformed JSON, schema errors and absent excerpts
are retried. Rate limits and configuration/authentication failures skip directly
to a configured backup, avoiding repeated requests to the same failing provider.
Responses are limited to 1 MB. Raw provider errors and credentials are never
returned to the frontend. Supported notes contain 80-60,000 characters.

Error payloads use `{"detail":{"code":"...","message":"..."}}`:

| HTTP status | Meaning |
| --- | --- |
| 404 | Saved note not found |
| 422 | Invalid request or unsuitable note length |
| 429 | Provider rate limit/quota exhausted |
| 502 | Malformed/invalid generation or provider/network failure |
| 503 | Provider configuration or notes storage not ready |
| 504 | Provider timed out |

Normal FastAPI request-validation errors use its standard detail array.

## Verification

From the repository root:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s backend/tests -v
cd frontend
npm ci
npm test
```

Backend tests simulate provider output for all three samples, a persisted SQLite
note, malformed responses, grounding, retries, fallback, timeouts, rate limits,
configuration errors and request validation. Frontend tests cover the rendered
controls and state, safe text rendering, switching notes during a pending
request, failures/retry, navigation and understood tracking.

Manual acceptance with a real configured provider: run both servers, select each
sample, generate, review the summary/concepts, flip all cards, inspect excerpts,
then switch notes during generation. Open a saved note by passing its ID from
Notes or using `?note_id=<encoded-id>`. Test on a narrow viewport and with the
keyboard. Live-provider quality and visual browser checks remain manual steps.

Generated study sets and the understood counter are session-only. Reloading
requires regenerating the study set; saved notes remain in the shared database.
Attempt/score persistence belongs to the Quiz/Results modules and is not changed.

API references: [Chat Completions](https://developers.openai.com/api/reference/resources/chat)
and [HTTPX async requests](https://www.python-httpx.org/async/).
