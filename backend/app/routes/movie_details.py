import os
import httpx
from fastapi import APIRouter
from pydantic import BaseModel, Field
from app.db import SessionLocal
from app.models import Movie

TMDB_TOKEN = os.getenv("TMDB_TOKEN")
TMDB_BASE = "https://api.themoviedb.org/3"
TMDB_IMAGE_BASE = os.getenv("TMDB_IMAGE_BASE", "https://image.tmdb.org/t/p/w500")

router = APIRouter()

class MovieDetailsRequest(BaseModel):
    title: str = Field(..., min_length=1)

def _poster_url(path: str | None):
    return (TMDB_IMAGE_BASE + path) if path else None

async def tmdb_search_movie(title: str):
    headers = {"Authorization": f"Bearer {TMDB_TOKEN}"}
    params = {"query": title, "language": "en-US", "page": 1}
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.get(f"{TMDB_BASE}/search/movie", headers=headers, params=params)
        r.raise_for_status()
        data = r.json()
        results = data.get("results", [])
        return results[0] if results else None

@router.post("/movie-details")
async def movie_details(req: MovieDetailsRequest):
    title = req.title.strip()

    db = SessionLocal()
    try:
        # 1) Search in DB first
        movie = (
            db.query(Movie)
            .filter(Movie.title.ilike(f"%{title}%"))
            .order_by(Movie.vote_count.desc())
            .first()
        )

        if movie:
            return {
                "found": True,
                "source": "db",
                "movie": {
                    "tmdb_id": movie.tmdb_id,
                    "title": movie.title,
                    "year": movie.release_year,
                    "overview": movie.overview,
                    "vote_average": movie.vote_average,
                    "vote_count": movie.vote_count,
                    "poster_url": _poster_url(movie.poster_path),
                },
            }

        # 2) Fallback to TMDb search
        tm = await tmdb_search_movie(title)
        if not tm:
            return {"found": False, "source": "none", "movie": None}

        return {
            "found": True,
            "source": "tmdb",
            "movie": {
                "tmdb_id": tm.get("id"),
                "title": tm.get("title"),
                "year": int((tm.get("release_date") or "0000")[:4] or 0),
                "overview": tm.get("overview"),
                "vote_average": tm.get("vote_average") or 0,
                "vote_count": tm.get("vote_count") or 0,
                "poster_url": _poster_url(tm.get("poster_path")),
            },
        }
    finally:
        db.close()
