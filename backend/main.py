"""Application wiring only. Team members implement their own routers."""

from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.routes import notes, progress, quiz, results, study

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

app = FastAPI(title="StudyBuddy Team Starter")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"],
)

for router in (notes.router, study.router, quiz.router, results.router, progress.router):
    app.include_router(router)


@app.get("/api/health", tags=["health"])
def health():
    return {"status": "ok", "stage": "scaffold"}
