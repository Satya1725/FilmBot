import os
from fastapi import APIRouter
from app.db import SessionLocal
from app.models import Movie
from app.services.vector_service import search_similar_by_id

TMDB_IMAGE_BASE = os.getenv("TMDB_IMAGE_BASE", "https://image.tmdb.org/t/p/w500")
router = APIRouter()

@router.get("/movies/{tmdb_id}/similar")
def similar_movies(tmdb_id: int, threshold: float = 0.65, limit: int = 12):
    hits = search_similar_by_id(tmdb_id, limit=limit, score_threshold=threshold)

    db = SessionLocal()
    try:
        out = []
        for h in hits:
            mid = int(getattr(h, "id"))
            if mid == tmdb_id:
                continue
            m = db.query(Movie).filter(Movie.tmdb_id == mid).first()
            if not m:
                continue
            out.append({
                "tmdb_id": m.tmdb_id,
                "title": m.title,
                "year": m.release_year,
                "poster_url": (TMDB_IMAGE_BASE + m.poster_path) if m.poster_path else None,
                "score": float(getattr(h, "score", 0.0)),
            })
        return {"tmdb_id": tmdb_id, "threshold": threshold, "results": out}
    finally:
        db.close()
