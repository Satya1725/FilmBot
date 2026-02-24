from __future__ import annotations
from typing import Any
import re

from app.db import SessionLocal
from app.models import Movie
from app.services.vector_service import search as qdrant_search  # your existing search(q, limit)
from app.services.tmdb_chat_service import search_movie, movie_videos, pick_trailer_url, to_card

# --- Simple "LLM-like" explanation without an LLM ---
# (Later, you can plug a real LLM here)
def build_explanation(query: str, movies: list[dict[str, Any]]) -> str:
    q = query.strip()
    if not movies:
        return "I couldn’t find a strong match in my film database. Try a different query."

    # pull common signals
    top_titles = ", ".join([m["title"] for m in movies[:4]])

    # super light heuristic
    if "space" in q.lower():
        return (
            f"These match because they’re strongly associated with space settings and sci-fi themes. "
            f"Top picks: {top_titles}."
        )
    if "director" in q.lower() or "movies" in q.lower():
        return (
            f"These results match based on director/filmography signals and semantic similarity in plot + metadata. "
            f"Top picks: {top_titles}."
        )
    if "trailer" in q.lower():
        return f"I found the best match for your trailer request: {movies[0]['title']}."

    return (
        f"I matched your query using semantic search over movie plots + metadata. "
        f"Here are the closest matches: {top_titles}."
    )


def extract_tmdb_ids_from_hits(hits: list[dict]) -> list[int]:
    """
    Your qdrant payload must contain tmdb_id (recommended).
    Example payload: {"tmdb_id": 157336, "title":"Interstellar", ...}
    """
    ids = []
    for h in hits:
        payload = h.get("payload") or {}
        tmdb_id = payload.get("tmdb_id")
        if isinstance(tmdb_id, int):
            ids.append(tmdb_id)
    return ids


async def rag_recommend_cards(query: str, limit: int = 8, enrich_tmdb: bool = True) -> dict:
    """
    Returns:
      - cards: for UI
      - sources: small list of evidence used
      - explanation: text
    """

    # 1) Qdrant semantic search
    hits = qdrant_search(query, limit=limit)  # your current function returns list
    tmdb_ids = extract_tmdb_ids_from_hits(hits)

    # Build sources
    sources = []
    for h in hits:
        payload = h.get("payload") or {}
        sources.append({
            "tmdb_id": payload.get("tmdb_id"),
            "title": payload.get("title"),
            "score": h.get("score"),
        })

    # 2) Fetch movies from DB by tmdb_id
    cards = []
    db = SessionLocal()
    try:
        if tmdb_ids:
            rows = db.query(Movie).filter(Movie.tmdb_id.in_(tmdb_ids)).all()
        else:
            rows = []

        row_by_id = {r.tmdb_id: r for r in rows}

        # 3) Build cards (DB first, TMDb enrich optional)
        for tmdb_id in tmdb_ids[:limit]:
            r = row_by_id.get(tmdb_id)

            if r:
                base_card = {
                    "id": r.tmdb_id,
                    "tmdb_id": r.tmdb_id,
                    "title": r.title,
                    "year": r.release_year or 0,
                    "overview": r.overview or "No description available.",
                    "poster_url": None,  # will be enriched if needed
                    "rating": r.vote_average or 0,
                    "votes": r.vote_count or 0,
                    "source": "DB+QDRANT",
                    "trailer_url": None,
                }
            else:
                base_card = {
                    "id": tmdb_id,
                    "tmdb_id": tmdb_id,
                    "title": f"TMDb #{tmdb_id}",
                    "year": 0,
                    "overview": "No description available.",
                    "poster_url": None,
                    "rating": 0,
                    "votes": 0,
                    "source": "QDRANT",
                    "trailer_url": None,
                }

            # Optional TMDb enrichment
            if enrich_tmdb:
                # If DB row missing poster/overview, enrich
                tm = await search_movie(base_card["title"]) if (not r or not r.overview) else None
                # If we already have tmdb_id, better to use /movie/{id}, but to keep it minimal we do search_movie here.
                # You can upgrade to /movie/{id} detail call for accuracy.

                # If search_movie returns something different, only apply safe fields
                if tm:
                    tm_trailer = None
                    try:
                        vids = await movie_videos(tm["id"])
                        tm_trailer = pick_trailer_url(vids)
                    except Exception:
                        tm_trailer = None

                    # reuse helper to_card for consistency
                    card = to_card(tm, trailer_url=tm_trailer)
                    card["source"] = "DB+QDRANT+TMDB" if r else "QDRANT+TMDB"
                    cards.append(card)
                else:
                    cards.append(base_card)
            else:
                cards.append(base_card)

    finally:
        db.close()

    # 4) Explanation text
    explanation = build_explanation(query, cards)

    return {
        "cards": cards,
        "sources": sources[:limit],
        "explanation": explanation,
    }
