"""Ranjeet: implement POST /api/quizzes/generate with structured validation.

Coordinate POST /api/attempts with Anamika in results.py; register it only once.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/api/quizzes", tags=["quizzes"])
