"""Rushikesh: implement GET /api/progress from persisted attempts."""

from fastapi import APIRouter

router = APIRouter(prefix="/api/progress", tags=["progress"])
