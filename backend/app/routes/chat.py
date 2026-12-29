# from fastapi import APIRouter
# from pydantic import BaseModel, Field
# import re

# from app.db import SessionLocal
# from app.models import BoxOffice

# router = APIRouter()


# class ChatRequest(BaseModel):
#     message: str = Field(..., min_length=1)


# # ------------------------
# # Guardrails
# # ------------------------

# FILM_KEYWORDS = [
#     "movie", "film", "actor", "actress", "director",
#     "cinema", "box office", "collection",
#     "hollywood", "bollywood", "tollywood",
#     "netflix", "series", "ott"
# ]


# def is_film_related(text: str) -> bool:
#     t = text.lower()
#     return any(k in t for k in FILM_KEYWORDS) or bool(re.search(r"\b(19|20)\d{2}\b", t))


# def is_boxoffice_query(text: str) -> bool:
#     t = text.lower()
#     return any(k in t for k in [
#         "box office",
#         "collection",
#         "highest grosser",
#         "top gross",
#         "grossers",
#         "list of movies",
#         "highest collection"
#     ])


# def extract_year(text: str) -> int | None:
#     m = re.search(r"\b(19|20)\d{2}\b", text)
#     if m:
#         return int(m.group(0))
#     return None


# # ------------------------
# # Route
# # ------------------------

# @router.post("/chat")
# def chat(req: ChatRequest):
#     msg = req.message.strip()

#     # Empty or junk input
#     if len(msg) < 3:
#         return {
#             "type": "text",
#             "answer": "Please enter a proper movie-related question."
#         }

#     # Hard domain restriction
#     if not is_film_related(msg):
#         return {
#             "type": "error",
#             "answer": (
#                 "❌ This doesn't look like a movie-related question.\n\n"
#                 "🎬 I only understand cinema topics.\n\n"
#                 "Try examples like:\n"
#                 "• List movies in 2024\n"
#                 "• Highest grosser of 2023\n"
#                 "• Movies like Interstellar"
#             )
#         }

#     # Box office flow
#     if is_boxoffice_query(msg):
#         year = extract_year(msg)

#         if not year:
#             return {
#                 "type": "text",
#                 "answer": "Please mention a year (example: 'list movies in 2025')."
#             }

#         db = SessionLocal()
#         try:
#             items = (
#                 db.query(BoxOffice)
#                 .filter(BoxOffice.year == year)
#                 .order_by(BoxOffice.worldwide_gross.desc())
#                 .all()
#             )

#             if not items:
#                 return {
#                     "type": "text",
#                     "answer": f"No box office data found for {year}. Please import data first."
#                 }

#             rows = [
#                 {
#                     "movie": it.movie.title,
#                     "gross": it.worldwide_gross,
#                     "currency": it.currency,
#                 }
#                 for it in items
#             ]

#             highest = rows[0]

#             return {
#                 "type": "table",
#                 "title": f"Movies in {year} (Box Office)",
#                 "highest_grosser": highest,
#                 "rows": rows
#             }

#         finally:
#             db.close()

#     # ------------------------
#     # Fallback: general movie chat
#     # ------------------------

#     return {
#         "type": "text",
#         "answer": (
#             "I understood your question is movie-related 👍\n\n"
#             "However this query isn't supported yet.\n\n"
#             "Currently I support:\n"
#             "🎬 Year-wise box office\n"
#             "🎬 Highest grossers\n\n"
#             "More features coming soon!"
#         )
#     }



from fastapi import APIRouter
from pydantic import BaseModel, Field
import re
from app.models import BoxOffice, Movie


from app.db import SessionLocal 

from app.services.tmdb_chat_service import (
    search_movie,
    movie_videos,
    pick_trailer_url,
    search_person,
    person_movie_credits,
    get_genre_map,
    search_keyword_id,
    discover_movies,
    to_card,
)
from app.services.rag_chat_service import rag_recommend_cards

router = APIRouter()

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    

FILM_KEYWORDS = [
    "movie", "film", "actor", "actress", "director",
    "cinema", "box office", "collection", "trailer",
    "hollywood", "bollywood", "tollywood",
    "netflix", "series", "ott",
    "sci-fi", "scifi", "space", "genre"
]

# def is_film_related(text: str) -> bool:
#     t = text.lower()
#     return any(k in t for k in FILM_KEYWORDS) or bool(re.search(r"\b(19|20)\d{2}\b", t))

async def is_film_query(text: str) -> bool:
    t = text.lower()

    # Fast keyword / year check
    if any(k in t for k in FILM_KEYWORDS):
        return True

    if re.search(r"\b(19|20)\d{2}\b", t):
        return True

    # Fallback: try TMDb movie lookup (real-world behavior)
    try:
        m = await search_movie(text)
        if m:
            return True
    except Exception:
        pass

    return False

def is_list_query(text: str) -> bool:
    t = text.lower()
    return any(k in t for k in ["list", "table", "show", "give me", "all movies", "movies in"])



def is_boxoffice_query(text: str) -> bool:
    t = text.lower()
    return any(k in t for k in [
        "box office", "collection", "highest grosser", "top gross", "grossers", "highest collection"
    ])

def extract_year(text: str) -> int | None:
    m = re.search(r"\b(19|20)\d{2}\b", text)
    return int(m.group(0)) if m else None

def is_trailer_query(text: str) -> bool:
    t = text.lower()
    return "trailer" in t or "teaser" in t

def extract_trailer_title(text: str) -> str | None:
    # "saaho trailer" / "trailer of saaho"
    t = text.lower().strip()
    t = re.sub(r"\b(trailer|teaser)\b", "", t).strip()
    t = re.sub(r"\b(of|for|please|give me|show me)\b", "", t).strip()
    return t.strip() if t else None

def looks_like_director_movies_query(text: str) -> bool:
    t = text.lower()
    return "movies" in t or "films" in t

def extract_person_name(text: str) -> str:
    # "rajamouli movies" -> "rajamouli"
    t = re.sub(r"\b(movies|films|directed by|director|of)\b", "", text, flags=re.I)
    return t.strip()

def looks_like_reco_query(text: str) -> bool:
    t = text.lower()
    return any(k in t for k in ["any", "suggest", "recommend", "movies like", "movies in", "sci-fi", "space", "thriller", "romance"])



@router.post("/chat")
async def chat(req: ChatRequest):
    msg = req.message.strip()

    if len(msg) < 3:
        return {"type": "text", "answer": "Please enter a proper movie-related question."}

    if not await is_film_query(msg):
        return {
            "type": "error",
            "answer": (
                "❌ This doesn't look like a movie-related question.\n\n"
                "🎬 I only answer cinema topics.\n\n"
                "Try:\n"
                "• Saaho trailer\n"
                "• any sci-fi movies in space\n"
                "• rajamouli movies\n"
                "• highest grosser of 2023"
            )
        }

    # 1) Year-based movie list (TABLE) without box office
    year = extract_year(msg)

    if year and is_list_query(msg) and not is_boxoffice_query(msg):
        db = SessionLocal()
        try:
            items = (
                db.query(Movie)
                .filter(Movie.release_year == year)
                .order_by(Movie.vote_count.desc())
                .limit(50)
                .all()
            )

            if not items:
                return {
                    "type": "text",
                    "answer": f"I don't have movies stored for {year} yet. Run ingestion: python -m scripts.ingest_tmdb {year}"
                }

            rows = [
                {
                    "tmdb_id": m.tmdb_id,
                    "movie": m.title,
                    "year": m.release_year,
                    "rating": float(m.vote_average or 0),
                    "votes": int(m.vote_count or 0),
                }
                for m in items
            ]

            return {
                "type": "table_movies",
                "title": f"Movies in {year}",
                "rows": rows
            }

        finally:
            db.close()

    # 2) Box office -> TABLE
    if is_boxoffice_query(msg):
        year = extract_year(msg)
        if not year:
            return {"type": "text", "answer": "Please mention a year (example: 'highest grosser of 2025')."}

        db = SessionLocal()
        try:
            items = (
                db.query(BoxOffice)
                .filter(BoxOffice.year == year)
                .order_by(BoxOffice.worldwide_gross.desc())
                .all()
            )
            if not items:
                return {"type": "text", "answer": f"No box office data found for {year}. Please import data first."}

            rows = [{"movie": it.movie.title, "gross": it.worldwide_gross, "currency": it.currency} for it in items]
            return {"type": "table", "title": f"Movies in {year} (Box Office)", "highest_grosser": rows[0], "rows": rows}
        finally:
            db.close()

    # 3) Trailer -> CARDS (one card with trailer)
    if is_trailer_query(msg):
        title = extract_trailer_title(msg)
        if not title:
            return {"type": "text", "answer": "Please mention the movie name (example: 'Saaho trailer')."}

        m = await search_movie(title)
        if not m:
            return {"type": "text", "answer": f"I couldn't find '{title}' on TMDb."}

        vids = await movie_videos(m["id"])
        trailer = pick_trailer_url(vids)

        return {
            "type": "cards",
            "title": f"Trailer: {m.get('title')}",
            "cards": [to_card(m, trailer_url=trailer)],
        }

    # 4) Sci-fi in space -> CARDS
    t = msg.lower()
    if ("sci-fi" in t or "scifi" in t or "science fiction" in t) and ("space" in t or "astronaut" in t or "planet" in t):
        gmap = await get_genre_map()
        sci_id = gmap.get("science fiction")
        kw_id = await search_keyword_id("space")

        results = await discover_movies(genre_id=sci_id, keyword_id=kw_id)
        if not results:
            return {"type": "text", "answer": "I couldn't find sci-fi space movies right now. Try another phrasing."}

        return {
            "type": "cards",
            "title": "Sci-Fi Movies in Space",
            "cards": [to_card(x) for x in results],
        }

    # 5) Director movies -> CARDS (Rajamouli movies)
    if looks_like_director_movies_query(msg):
        name = extract_person_name(msg)
        if len(name) >= 3:
            p = await search_person(name)
            if p:
                credits = await person_movie_credits(p["id"])
                crew = credits.get("crew", [])
                directed = [c for c in crew if c.get("job") == "Director"]
                directed.sort(key=lambda x: (x.get("vote_count") or 0, x.get("popularity") or 0), reverse=True)

                if directed:
                    return {
                        "type": "cards",
                        "title": f"Movies directed by {p.get('name')}",
                        "cards": [to_card(x) for x in directed[:12]],
                    }

    # 6) Recommendation query -> RAG CARDS (MOVED BEFORE default search)
    if looks_like_reco_query(msg):
        rag = await rag_recommend_cards(msg, limit=8, enrich_tmdb=True)
        return {
            "type": "rag_cards",
            "title": "Recommendations",
            "answer": rag["explanation"],
            "cards": rag["cards"],
            "sources": rag["sources"],
        }

    # 7) Default: movie search -> 1 card WITH TRAILER
    m = await search_movie(msg)
    if m:
        trailer_url = None
        try:
            vids = await movie_videos(m["id"])
            trailer_url = pick_trailer_url(vids)
        except Exception:
            pass
        return {"type": "cards", "title": "Top match", "cards": [to_card(m, trailer_url=trailer_url)]}

    # 8) Fallback
    return {
        "type": "text",
        "answer": (
            "I understood it's movie-related, but I couldn't find a match.\n\n"
            "Try:\n"
            "• '<movie> trailer'\n"
            "• '<director> movies'\n"
            "• 'sci-fi movies in space'\n"
            "• 'suggest a thriller movie'"
        )
    }
