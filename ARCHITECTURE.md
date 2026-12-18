# StudyBuddy — Team Architecture

This is a proposed architecture for the Microland Campus Build Challenge. The problem statement and any change request from the panel take priority. The team should agree on the interfaces below before implementation.

## Goal and required flow

Build one web app that lets a student add notes, study an AI-generated summary and flashcards, take a quiz, review results, and see progress over time. Notes, attempts, and scores must persist after refresh.

Demo flow: **Add note → summary and at least 8 flashcards → 5-question quiz → results → complete a second attempt → progress → refresh → demonstrate malformed AI output handling.**

## Team ownership

| Owner | Module | Main responsibilities |
| --- | --- | --- |
| Santosh | 1. Notes Library and storage | Upload or paste notes, list title/subject/date, delete notes, provide selected note and persistent storage. Load all three sample notes. |
| Krishna | 2. Study View | Generate a summary, key concepts and at least 8 note-based flashcards. Provide a flip-style study interface. |
| Ranjeet | 3. Quiz Setup & Quiz | Configure 5–10 questions, difficulty and MCQ/true-false type; generate and validate structured quiz data; show one question at a time with a timer; submit answers. |
| Anamika | 4. Results | Show total score, correct answers and explanations, and topic scores whose totals match the overall score. |
| Rushikesh | 5. Progress Dashboard | Show attempt history, score trend chart and weak topics across attempts. Verify behavior after at least two attempts. |

Each person commits their own module from their own GitHub account. Record each GitHub username and final module in the team README.

## Proposed stack

- **Frontend:** Node.js development environment; framework to be confirmed by the team. React with Vite is one option if the team is comfortable with it.
- **Backend:** Python FastAPI with separate routers for notes, study, quiz, results and progress.
- **Storage:** SQLite through a shared backend storage layer, so notes and attempts survive refresh and every screen sees the same data.
- **LLM:** A shared backend helper using a working provider and model, with a separately configured backup where available. Keys stay in local environment variables or `.env`.

Confirm exact framework, ports, packages, database ownership and API contracts together. Node.js runs the frontend tooling; FastAPI serves backend routes.

## How components connect

```mermaid
flowchart LR
    U[Student in browser] --> F[Frontend screens]
    F -->|HTTP JSON| A[FastAPI routes]
    A --> D[(SQLite: notes and attempts)]
    A --> L[Shared LLM helper]
    L --> P[Primary LLM API]
    L --> B[Backup LLM API]
```

1. Notes Library stores or loads a note and passes its ID to the other screens.
2. Study View requests a summary and flashcards for that note.
3. Quiz Setup sends the note ID and settings to FastAPI. The backend retrieves the selected note and generates and validates the quiz.
4. Quiz submits answers. The backend scores and stores an attempt, including the questions and topic tags needed for later review.
5. Results reads that attempt. Progress calculates trends and weak topics from saved attempts.

## Suggested project layout

```text
Study-Buddy-Microland/
├── backend/
│   ├── main.py                 # FastAPI app and router registration
│   ├── database.py             # Shared persistence
│   ├── schemas.py              # Shared request/response validation
│   ├── llm.py                  # Shared provider calls and errors
│   └── routes/
│       ├── notes.py            # Santosh
│       ├── study.py            # Krishna
│       ├── quiz.py             # Ranjeet
│       ├── results.py          # Anamika
│       └── progress.py         # Rushikesh
├── frontend/
│   └── src/                    # Separate screen components by owner
├── data/                       # Supplied sample notes
├── .env.example                # Placeholder values only
├── .gitignore
├── README.md
├── PROMPTS.md
└── slides.pdf
```

This is a suggested layout, not a requirement. One member should own each shared file to reduce conflicts. The team should confirm the actual structure before coding.

## Data contract — agree before building

These names are proposals. Share the final schema with everyone.

**Note**

```json
{"id": "note-id", "title": "Transport Layer", "subject": "Computer Networks", "content": "...", "created_at": "2026-12-18T10:00:00"}
```

**Validated quiz question**

```json
{
  "id": "q1",
  "type": "mcq",
  "topic": "TCP vs UDP",
  "question": "Which protocol guarantees in-order delivery?",
  "options": ["UDP", "TCP", "DNS", "IP"],
  "answer": "TCP",
  "explanation": "TCP uses sequence numbers, acknowledgements and retransmission.",
  "source_excerpt": "TCP is connection-oriented and reliable."
}
```

The sample quiz data uses the same core fields. `source_excerpt` is a proposed addition to help check whether a question is grounded in the selected note.

**Attempt**

```json
{
  "id": "attempt-id",
  "note_id": "note-id",
  "created_at": "2026-12-18T11:00:00",
  "score": 4,
  "total": 5,
  "answers": [
    {"question_id": "q1", "selected": "TCP", "correct": true, "topic": "TCP vs UDP"}
  ]
}
```

Persist the question, options, correct answer and explanation with each attempt as well, so Results can be reconstructed after refresh. Do not show correct answers in the active quiz UI before submission.

## Proposed API routes

| Method | Route | Purpose | Owner |
| --- | --- | --- | --- |
| GET | `/api/notes` | List saved notes | Santosh |
| POST | `/api/notes` | Save a pasted or uploaded note | Santosh |
| GET | `/api/notes/{id}` | Read the selected note | Santosh |
| DELETE | `/api/notes/{id}` | Delete a note | Santosh |
| POST | `/api/study/generate` | Generate summary, concepts and flashcards for a note | Krishna |
| POST | `/api/quizzes/generate` | Generate and validate a quiz from a selected note | Ranjeet |
| POST | `/api/attempts` | Submit answers, calculate and persist an attempt | Coordinate Ranjeet and Anamika |
| GET | `/api/attempts/{id}` | Return results for an attempt | Anamika |
| GET | `/api/progress` | Return attempt history, trend and topic aggregates | Rushikesh |

Agree whether upload uses multipart form data or extracted text, who implements scoring, and whether quizzes are stored before submission. Configure frontend/backend ports and CORS consistently.

## Quiz generation and validation

- Validate user input: a valid note, 5–10 questions, supported difficulty and supported question type.
- Ask the LLM for JSON using only the selected note. Each question needs an ID, type, topic, question, options, answer and explanation. Ask for a supporting note excerpt where feasible.
- Parse JSON and validate the full structure before showing it. Check the requested question count, non-empty fields, allowed types, correct answer in options, and suitable true/false choices.
- A valid JSON schema does **not** prove the content is true or grounded. Check that the source excerpt exists in the selected note where feasible, and review questions for answerability.
- On malformed output, retry within a small agreed limit or show a clear error. Handle timeout and rate-limit errors without crashing.
- Decide timer duration and what happens at expiry together. The brief requires a timer but does not specify those details.

## Shared rules and integration

- Two live LLM features are required: study summary/flashcards and quiz generation.
- Enforce business rules in backend code and display useful messages when an action is blocked.
- Keep keys server-side. Add `.env` to `.gitignore`, and commit only placeholder values in `.env.example`. Never commit tokens or keys.
- Keep AI chat history. Record 3–5 useful prompts and one AI mistake with its fix per member in `PROMPTS.md`.
- Integrate early. Check the complete five-screen flow, two attempts, persistence and malformed LLM response before code freeze.
- The change request is scheduled for **12:15** in the problem statement. Confirm timing and code-freeze instructions with the panel.

## Git workflow

Each member clones the shared repository and commits their own work. Agree on branches and integration with the team before starting. Pull or fetch regularly and push at least every 30 minutes as instructed.

```bash
git status
git add path/to/your/files
git commit -m "Describe your module change"
git pull --rebase origin main
git push origin main
```

These commands assume everyone is working directly on `main`. If using feature branches, push your own branch and integrate according to the team's agreed workflow. Resolve conflicts with the affected owner. Never force-push shared history.

## Submission

- One accessible team repository, public or shared with the panel as instructed.
- `README.md` with setup and run instructions, team names, GitHub usernames, module ownership, LLM provider/model, and completed and incomplete features.
- `.env.example` with placeholders only.
- `PROMPTS.md` with each member's key prompts and one AI error and fix.
- Three-slide PDF covering what was built, architecture and LLM error handling, and AI usage plus the change request.
- Final push before code freeze. Follow the panel's confirmed submission timing.
