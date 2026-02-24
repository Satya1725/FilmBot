from fastapi import APIRouter
from app.services.fuzzy_service import get_all_titles
from rapidfuzz import process

router = APIRouter()

@router.get("/autocomplete")
def autocomplete(q: str):
    titles = get_all_titles()
    matches = process.extract(q, titles, limit=8)
    return [m[0] for m in matches]
