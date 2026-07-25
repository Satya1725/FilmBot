import os
import logging
from typing import Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field
from sqlalchemy import or_

from app.db import SessionLocal
from app.models import Movie
from app.services.vector_service import search
from app.services.tmdb_service import search_tmdb

logger = logging.getLogger(__name__)

TMDB_IMAGE_BASE = os.getenv("TMDB_IMAGE_BASE", "https://image.tmdb.org/t/p/w500")

# Below this cosine similarity, a "hit" is probably noise rather than a real
# semantic match for an abstract query like "freedom fighter, rebellion" -
# so we don't trust it and fall through to keyword/TMDB search instead.
# Tune this via env var once you see real score distributions in your logs.
VECTOR_SCORE_THRESHOLD = float(os.getenv("MOVIE_FINDER_SCORE_THRESHOLD", "0.25"))

router = APIRouter()


class MovieFinderRequest(BaseModel):
    genre: str = Field(..., min_length=1)
    character: str = Field(..., min_length=1)
    theme: str = Field(..., min_length=1)


def _serialize(m: Movie, score: Optional[float], reason: str, source: str) -> dict:
    return {
        "title": m.title,
        "year": m.release_year,
        "summary": m.overview or "No summary available.",
        "poster_url": (TMDB_IMAGE_BASE + m.poster_path) if m.poster_path else None,
        "score": score,
        "reason": reason,
        "source": source,
    }


def _vector_search(db, req: MovieFinderRequest) -> list[dict]:
    q = f"Genre: {req.genre}. Character: {req.character}. Theme: {req.theme}."
    hits = search(q, limit=10)  # pull more than 5 so filtering by score still leaves options

    matches = []
    for h in hits:
        score = float(getattr(h, "score", 0.0) or 0.0)
        if score < VECTOR_SCORE_THRESHOLD:
            logger.debug("Dropping low-confidence hit id=%r score=%.3f", h.id, score)
            continue

        try:
            tmdb_id = int(h.id)
        except (TypeError, ValueError):
            logger.warning("Skipping hit with non-numeric id: %r", h.id)
            continue

        m = db.query(Movie).filter(Movie.tmdb_id == tmdb_id).first()
        if not m:
            continue

        matches.append(_serialize(
            m, score,
            "Matched via semantic search on your Genre+Character+Theme prompt.",
            "vector",
        ))
        if len(matches) >= 5:
            break

    return matches


def _keyword_db_search(db, req: MovieFinderRequest) -> list[dict]:
    """
    Fallback when the vector index has nothing confident: plain keyword
    search against the local DB across title/overview/genre. This catches
    cases where the movie exists locally but wasn't embedded with enough
    thematic context to surface via cosine similarity.
    """
    keywords = set()
    for phrase in (req.genre, req.character, req.theme):
        keywords.update(
            w.strip().lower() for w in phrase.replace(",", " ").split() if len(w.strip()) > 2
        )

    if not keywords:
        return []

    conditions = []
    for kw in keywords:
        like = f"%{kw}%"
        conditions.append(Movie.title.ilike(like))
        if hasattr(Movie, "overview"):
            conditions.append(Movie.overview.ilike(like))
        if hasattr(Movie, "genres"):
            conditions.append(Movie.genres.ilike(like))

    rows = db.query(Movie).filter(or_(*conditions)).limit(5).all()

    return [
        _serialize(m, None, "Matched via keyword search on title/overview/genre.", "db_keyword")
        for m in rows
    ]





# def _tmdb_fallback_search(req: MovieFinderRequest) -> list[dict]:
#     """Last resort: ask TMDB directly so the user still gets something
#     useful even if the movie isn't in the local catalog yet."""
#     query = f"{req.genre} {req.character} {req.theme}"
#     try:
#         results = search_tmdb(query, limit=5)
#     except Exception:
#         logger.exception("TMDB fallback search failed")
#         return []

#     matches = []
#     for r in results:
#         poster_path = r.get("poster_path")
#         matches.append({
#             "title": r.get("title") or r.get("name"),
#             "year": (r.get("release_date") or "")[:4] or None,
#             "summary": r.get("overview") or "No summary available.",
#             "poster_url": (TMDB_IMAGE_BASE + poster_path) if poster_path else None,
#             "score": r.get("vote_average"),
#             "reason": "Matched via TMDB search (not yet in your local catalog).",
#             "source": "tmdb",
#         })
#     return matches


# @router.post("/movie-finder")
# def movie_finder(req: MovieFinderRequest):
#     db = SessionLocal()
#     try:
#         vector_matches = _vector_search(db, req)
#         keyword_matches = _keyword_db_search(db, req)
#         tmdb_matches = _tmdb_fallback_search(req)
#         # matches = _vector_search(db, req)
#         matches = vector_matches + keyword_matches + tmdb_matches

#         if not matches:
#             matches = _keyword_db_search(db, req)

#         if not matches:
#             matches = _tmdb_fallback_search(req)

#         return {"matches": matches}
#     finally:
#         db.close()

def _tmdb_fallback_search(req: MovieFinderRequest) -> list[dict]:
    queries = [
        req.genre,
        req.character,
        req.theme,
        f"{req.genre} {req.theme}",
        f"{req.character} {req.theme}",
    ]

    matches = []
    seen = set()

    for query in queries:
        try:
            results = search_tmdb(query, limit=5)
        except Exception:
            logger.exception("TMDB search failed")
            continue

        for r in results:
            tmdb_id = r.get("id")
            if tmdb_id in seen:
                continue

            seen.add(tmdb_id)

            poster_path = r.get("poster_path")

            matches.append({
                "title": r.get("title") or r.get("name"),
                "year": (r.get("release_date") or "")[:4] or None,
                "summary": r.get("overview") or "No summary available.",
                "poster_url": (
                    TMDB_IMAGE_BASE + poster_path
                    if poster_path else None
                ),
                "score": r.get("vote_average"),
                "reason": f"Matched via TMDB search for '{query}'.",
                "source": "tmdb",
            })

    return matches


@router.post("/movie-finder")
def movie_finder(req: MovieFinderRequest):
    db = SessionLocal()
    try:
        # Run all searches
        vector_matches = _vector_search(db, req)
        keyword_matches = _keyword_db_search(db, req)
        tmdb_matches = _tmdb_fallback_search(req)

        # Merge all results
        all_matches = []
        seen = set()

        for source in (vector_matches, keyword_matches, tmdb_matches):
            for movie in source:
                key = (
                    (movie.get("title") or "").strip().lower(),
                    movie.get("year"),
                )

                if key in seen:
                    continue

                seen.add(key)
                all_matches.append(movie)

        # Optional: prioritize vector > keyword > tmdb
        all_matches.sort(
            key=lambda x: {
                "vector": 0,
                "db_keyword": 1,
                "tmdb": 2,
            }.get(x.get("source"), 3)
        )

        return {"matches": all_matches[:10]}

    finally:
        db.close()