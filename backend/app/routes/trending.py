import os
from fastapi import APIRouter
from app.services.tmdb_service import trending

TMDB_IMAGE_BASE = os.getenv("TMDB_IMAGE_BASE", "https://image.tmdb.org/t/p/w500")
router = APIRouter()

@router.get("/trending")
async def get_trending(window: str = "week", limit: int = 12):
    data = await trending(window=window)
    results = data.get("results", [])[:limit]
    out = []
    for m in results:
        out.append({
            "tmdb_id": m.get("id"),
            "title": m.get("title"),
            "year": int((m.get("release_date") or "0000")[:4] or 0),
            "poster_url": (TMDB_IMAGE_BASE + m["poster_path"]) if m.get("poster_path") else None,
        })
    return {"window": window, "results": out}
