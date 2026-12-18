# StudyBuddy - Team Starter

## Current integration preview

This preview connects the Study screen, quiz generation and results through a shared sample-note selector. From the repository root, start the FastAPI server with `python -m uvicorn backend.main:app --reload --port 8000`. In a second terminal run `cd frontend` then `npm run dev`, and open http://127.0.0.1:5173. Install backend dependencies from `backend/requirements.txt` first and configure the root `.env` from `.env.example` with an OpenAI-compatible LLM endpoint, model and API key.

The Notes upload/delete screen and Progress dashboard are not yet integrated. The layout can select supplied sample notes. Study, quiz and results require live API access for generation. Review generated questions against their source notes; validation cannot guarantee factual accuracy. The team still needs to complete the full demo and final submission requirements.

Minimal repository based on [the supplied architecture](ARCHITECTURE.md).
Krishna's Study module includes standalone frontend tooling and shared helpers.
Anamika's Results module is also present; Notes, Quiz and Progress remain placeholders
on this branch. Cross-module integration is still in progress.
Each member adds and commits their own implementation.

## Ownership

| Member | GitHub username | Backend file | Frontend folder |
| --- | --- | --- | --- |
| Santosh | TODO | backend/routes/notes.py; backend/database.py | frontend/src/notes/ |
| Krishna | TODO | backend/routes/study.py | frontend/src/study/ |
| Ranjeet | ranjeet-2 | backend/routes/quiz.py | frontend/src/quiz/ |
| Anamika | TODO | backend/routes/results.py | frontend/src/results/ |
| Rushikesh | TODO | backend/routes/progress.py | frontend/src/progress/ |

Fill in the remaining usernames. Agree on one owner each for main.py, schemas.py,
llm.py and shared frontend files. Ranjeet and Anamika coordinate attempt submission
and scoring in results.py. Proposed endpoints and data examples are in ARCHITECTURE.md.

## Setup

Clone this repository into a new folder:

```bash
git clone https://github.com/chinnikk-ee/Study-Buddy-Microland-Team.git
cd Study-Buddy-Microland-Team
```

Use Python 3.10+ for the backend. From the repository root on Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

On macOS/Linux, use .venv/bin/python and `cp .env.example .env` instead.
Check http://127.0.0.1:8000/api/health and http://127.0.0.1:8000/docs.
The Study endpoints are implemented alongside the health endpoint. Configure
LLM_BASE_URL, LLM_MODEL and LLM_API_KEY in the root .env, then restart the backend.
Use an OpenAI-compatible Chat Completions provider with JSON-mode support.
No API key or model is preconfigured; live generation requires your credentials.
Create .env only once so you do not overwrite existing local settings.

In a second terminal, run the standalone JavaScript Study screen:

```powershell
cd frontend
npm ci
npm run dev
```

Open http://127.0.0.1:5173. Use Node.js 24+, 22.13+, or 20.19+ within those
major versions. There are no frontend runtime packages; jsdom is used for tests.
See [frontend setup](frontend/README.md) and [Study integration](backend/STUDY_INTEGRATION.md).
The Study screen supports all three supplied sample notes immediately. Saved
notes use the read-only database.get_note interface; Santosh still implements
SQLite initialization, note uploads/CRUD and the Notes Library screen.

Verification:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s backend/tests -v
cd frontend
npm test
```

Tests simulate AI responses. Configure a real provider and perform a manual
quality review before treating the module as demo-ready.

## Add your module

Each member uses their own GitHub account and commits their own work. The repository
owner must give team members collaborator access before they can push to this
private repository. Use a feature branch per module to keep integration reviewable:

```bash
git switch main
git pull --ff-only origin main
git switch -c feature/your-module
```

Copy your module files into the assigned paths above. Keep the existing router
prefixes and register route handlers on `router`. Coordinate changes to shared
contracts, dependencies, navigation and configuration with their owners.

Example for Ranjeet (substitute your own paths and branch):

```bash
git add backend/routes/quiz.py frontend/src/quiz/
git commit -m "Add quiz module"
git push -u origin feature/your-module
```

Open a pull request into main on GitHub. Fetch regularly, merge origin/main into
your feature branch when needed, and resolve conflicts with the affected owner.
Push regularly according to the panel's instructions; never force-push shared
history. Do not copy an old .git folder, .env, database, node_modules or an entire
completed project into this repository.

## Status and integration checklist

Implemented: Study generation, typed response validation, source-excerpt
checks, shared provider calls with bounded retries/fallback, summary/concepts UI,
flip cards, navigation, understood tracking, sample-note selection, frontend
runner and automated tests. Results code is also present from the team main branch;
its shared storage, quiz and frontend integration still needs coordination.

Still pending: Notes CRUD/storage initialization, Quiz, Progress and shared app
navigation. Results includes attempt storage, but the full quiz-to-results flow
and shared database configuration remain to be integrated. Generated study sets and
understood tracking are session-only. Live provider verification remains pending.

- Agree on framework, shared-file owners, upload format and API payloads.
- Agree on quiz storage, timer duration/expiry and weak-topic calculation.
- Configure a working primary LLM provider/model and a backup where available.
- Verify note -> summary and at least 8 flashcards -> 5-question quiz -> results.
- Complete a second attempt, inspect progress, and verify persistence after refresh.
- Validate quiz counts (5-10), supported types, answer choices and grounding;
  keep correct answers server-side until submission.
- Demonstrate malformed LLM output handling, timeout and rate-limit behavior.
- Each member completes their section in [PROMPTS.md](PROMPTS.md).
- Update this README with final usernames, provider/model, setup and feature status.
- Add the final three-slide slides.pdf covering the build, architecture/error
  handling, and AI usage/change request. No placeholder PDF is included.
- Confirm panel access, change-request timing and final submission deadline.
