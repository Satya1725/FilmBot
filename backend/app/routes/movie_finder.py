import os
from fastapi import APIRouter
from pydantic import BaseModel, Field
from app.db import SessionLocal
from app.models import Movie
from app.services.vector_service import search

TMDB_IMAGE_BASE = os.getenv("TMDB_IMAGE_BASE", "https://image.tmdb.org/t/p/w500")

router = APIRouter()

class MovieFinderRequest(BaseModel):
    genre: str = Field(..., min_length=1)
    character: str = Field(..., min_length=1)
    theme: str = Field(..., min_length=1)

@router.post("/movie-finder")
def movie_finder(req: MovieFinderRequest):
    q = f"Genre: {req.genre}. Character: {req.character}. Theme: {req.theme}."
    hits = search(q, limit=5)

    db = SessionLocal()
    try:
        matches = []
        for h in hits:
            m = db.query(Movie).filter(Movie.tmdb_id == int(h.id)).first()
            if not m:
                continue
            matches.append({
                "title": m.title,
                "year": m.release_year,
                "summary": m.overview or "No summary available.",
                "poster_url": (TMDB_IMAGE_BASE + m.poster_path) if m.poster_path else None,
                "score": float(h.score),
                "reason": "Matched via semantic search on your Genre+Character+Theme prompt."
            })
        return {"matches": matches}
    finally:
        db.close()
