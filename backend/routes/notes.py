"""Santosh: implement GET/POST /api/notes and GET/DELETE /api/notes/{id}."""

from fastapi import APIRouter

router = APIRouter(prefix="/api/notes", tags=["notes"])
