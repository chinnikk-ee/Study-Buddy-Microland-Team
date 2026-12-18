# Frontend workspace

Use Node.js for frontend tooling. The architecture leaves the framework open;
React with Vite is an option. Agree on it before adding package.json, a lockfile,
the entry point and shared navigation. There is no frontend run command yet.

Each member copies or builds their screen inside their own src folder:

| Folder | Owner | Screen |
| --- | --- | --- |
| src/notes/ | Santosh | Notes Library and selected note |
| src/study/ | Krishna | Summary, concepts and flashcards |
| src/quiz/ | Ranjeet | Quiz setup, questions and timer |
| src/results/ | Anamika | Score, answers and topic breakdown |
| src/progress/ | Rushikesh | History, trends and weak topics |

Use port 5173 for local frontend development to match backend CORS. The backend
runs at http://127.0.0.1:8000. All data and LLM calls go through the backend.
Do not add API keys to frontend environment variables or source files.

Choose one owner for shared navigation, selected-note state and API utilities.
Coordinate shared changes before editing another member's files.
