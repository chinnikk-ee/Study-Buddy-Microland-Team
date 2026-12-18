# Frontend workspace

Krishna's Study View is a standalone JavaScript component. It runs without a
frontend framework and can be mounted inside the team's future application.

## Run

Use Node.js 24+, 22.13+, or 20.19+ within those major versions. Start the FastAPI
backend on port 8000, then from this folder run:

```bash
npm ci
npm run dev
```

Open http://127.0.0.1:5173. The local development server serves only frontend
assets; it is not a production hosting setup. No build step is needed. npm ci
installs jsdom for DOM tests; the screen has no runtime npm dependencies.

Choose a supplied sample, then select Build my study set. You need a configured
backend API key/model for generation. No mock content is presented as live AI.

## Integrate with Notes

Import the component and include src/study/study.css once:

```javascript
import { mountStudyView } from './src/study/study.js';
const view = mountStudyView(container, {
  noteId: selectedNote.id,
  apiBase: 'http://127.0.0.1:8000',
});
// When the student chooses another note:
view.setNote(anotherNote.id, anotherNote.title);
// When leaving/unmounting this screen:
view.destroy();
```

The standalone entry also accepts `?note_id=<encoded-saved-note-id>`. The
backend resolves that ID through the shared SQLite read interface. Until Notes
is implemented, use the three read-only samples. Sample IDs start with `sample:`;
reserve that prefix rather than assigning it to saved notes.

Only note IDs are sent to the generation endpoint. Never include API keys in
frontend files or frontend environment variables. Results are rendered as plain
text. Switching notes cancels the pending request and discards stale responses.
A 110-second frontend timeout bounds waiting for backend retries/fallback.
Generation and understood counts are session-only and reset on reload.

## Ownership

| Folder | Owner | Status |
| --- | --- | --- |
| src/notes/ | Santosh | Placeholder |
| src/study/ | Krishna | Implemented |
| src/quiz/ | Ranjeet | Placeholder |
| src/results/ | Anamika | Component present; shared app integration pending |
| src/progress/ | Rushikesh | Placeholder |

Coordinate shared navigation, selected-note state and entry-point changes before
integrating other modules. The development frontend port matches backend CORS.

## Tests

```bash
npm test
```

Node tests cover state transitions, cancellation, validation, API errors and
rendered DOM controls. They do not replace a visual browser review or live LLM
quality check. See ../backend/STUDY_INTEGRATION.md for the complete API contract.
