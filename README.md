# StudyBuddy - Team Starter

Minimal repository based on [the supplied architecture](ARCHITECTURE.md).
Only project wiring, module placeholders, sample notes and team documentation
are included. Each member adds and commits their own implementation.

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
Only the health endpoint is implemented; feature endpoints remain to be added.
The root .env loads at startup. Database and LLM settings are placeholders until
their shared helpers are implemented. No working provider or model is configured.

The frontend framework is still a team decision; see [frontend setup](frontend/README.md).
Port 5173 is reserved for it, and backend CORS permits localhost and 127.0.0.1
on that port. SQLite needs no separate server. Its persistence layer is still TODO.
The three existing sample notes are included in data/; Santosh implements loading.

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

Completed: starter app wiring, health endpoint, separate router placeholders,
frontend ownership folders, sample note files and contribution instructions.

Not implemented: all five screens and feature APIs, SQLite persistence, validation
schemas, LLM calls, scoring, charting and frontend tooling.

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
