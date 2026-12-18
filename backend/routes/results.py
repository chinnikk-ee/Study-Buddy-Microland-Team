"""Anamika: implement GET /api/attempts/{id} with scores and explanations.

Coordinate POST /api/attempts and server-side scoring/persistence with Ranjeet.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/api/attempts", tags=["attempts"])
