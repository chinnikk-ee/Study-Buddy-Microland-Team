"""Krishna: implement POST /api/study/generate (summary, concepts, 8+ cards)."""

from fastapi import APIRouter

router = APIRouter(prefix="/api/study", tags=["study"])
