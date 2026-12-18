# Quiz module integration

Ranjeet owns `backend/routes/quiz.py` and `frontend/src/quiz/quiz.js`. The frontend is a framework-independent ES module until the team agrees on the frontend framework.

```js
import { mountQuiz } from './src/quiz/quiz.js';
const unmount = mountQuiz(document.querySelector('#quiz'), {
  getSelectedNoteId: () => selectedNote.id,
  onComplete: ({ quiz_id, note_id, answers }) => {
    // Hand this to Anamika's agreed attempt-submission API.
  },
});
```

The default timer is five minutes for the entire quiz. At expiry it submits unanswered items as null through the callback. Calling `unmount()` stops the timer. The host must provide selected-note state and implement submission/results navigation; this module does not save an attempt itself.

`POST /api/quizzes/generate` accepts `{note_id: string, count: 5..10, difficulty: "easy"|"medium"|"hard", type: "mcq"|"true_false"}`. It returns `quiz_id`, `note_id` and questions without answers. Configure the provider via the root `.env` using `LLM_PROVIDER=groq` or `gemini`, `LLM_API_KEY`, `LLM_MODEL`, and optional `BACKUP_LLM_*`. Existing `GROQ_API_KEY`/`GEMINI_API_KEY` settings are supported when no generic provider is configured. Never put keys in frontend code.

Integration required: Santosh's SQLite `notes` table must have `id` and `content` columns and use the same `DATABASE_PATH`. This module stores `quizzes` with `id`, `note_id`, `questions_json` and `created_at`. `questions_json` is a JSON array in the same order as the public questions; array index is the question ID. It contains the correct answers, explanations and source excerpts. Coordinate this schema with Anamika so her attempt endpoint scores server-side and saves attempt snapshots. The notes database, attempt endpoint and frontend shell are not yet implemented in the team scaffold.

Question count, types, choices and exact source excerpts are validated. An excerpt existing in a note does not prove the generated question or answer is correct, so review outputs. Invalid JSON, invalid structure, quota and timeout result in a clear error or backup-provider attempt.
