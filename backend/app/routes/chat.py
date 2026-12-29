import asyncio
import re
from fastapi import APIRouter
from pydantic import BaseModel, Field
from sqlalchemy import or_

from app.db import SessionLocal
from app.models import BoxOffice, Movie
from app.services.rag_chat_service import rag_recommend_cards
from app.services.tmdb_chat_service import (
    _profile_url,
    discover_movies,
    get_genre_map,
    person_details,
    person_movie_credits,
    resolve_official_trailer,
    search_keyword_id,
    search_movie,
    search_movies,
    search_multi,
    search_person,
    to_card,
)

router = APIRouter()


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)


GREETING_RESPONSES = {
    "hi": "Hey! Ask me about any movie, character, actor, or director, or tell me what kind of film you want to watch.",
    "hii": "Hey! Ask me about any movie, character, actor, or director, or tell me what kind of film you want to watch.",
    "hello": "Hello! Tell me a movie, character, or director you want to look up, or ask for a recommendation.",
    "hey": "Hey there! What movie, director, or genre are you in the mood for?",
    "good morning": "Good morning! Looking up a movie or want a recommendation for later?",
    "good afternoon": "Good afternoon! Ask me about any movie, director, character, or trailer.",
    "good evening": "Good evening! What kind of movie are you thinking of watching?",
    "how are you": "Doing well and ready to talk movies. What film, director, or genre are you looking for?",
    "thanks": "Anytime! Let me know if you want to check another movie or director.",
    "thank you": "You're welcome! Ask anytime if you want more movie picks or details.",
    "bye": "See you later! Come back anytime you need a movie recommendation.",
    "ok": "Got it. Ask me about any movie, character, director, or trailer whenever you're ready.",
    "okay": "Got it. Ask me about any movie, character, director, or trailer whenever you're ready.",
}

HELP_WORDS = ("help", "what can you do", "how does this work", "commands", "features")

LANGUAGE_MAP = {
    "telugu": "te",
    "tollywood": "te",
    "hindi": "hi",
    "bollywood": "hi",
    "tamil": "ta",
    "kollywood": "ta",
    "malayalam": "ml",
    "mollywood": "ml",
    "kannada": "kn",
    "sandalwood": "kn",
    "korean": "ko",
    "japanese": "ja",
    "anime": "ja",
    "english": "en",
    "hollywood": "en",
    "spanish": "es",
    "french": "fr",
}

GENRE_ALIASES = {
    "sci-fi": "science fiction",
    "scifi": "science fiction",
    "science fiction": "science fiction",
    "action": "action",
    "adventure": "adventure",
    "animation": "animation",
    "animated": "animation",
    "comedy": "comedy",
    "funny": "comedy",
    "crime": "crime",
    "documentary": "documentary",
    "drama": "drama",
    "family": "family",
    "fantasy": "fantasy",
    "history": "history",
    "historical": "history",
    "horror": "horror",
    "scary": "horror",
    "music": "music",
    "musical": "music",
    "mystery": "mystery",
    "romance": "romance",
    "romantic": "romance",
    "love": "romance",
    "thriller": "thriller",
    "suspense": "thriller",
    "war": "war",
    "western": "western",
}

TOPIC_KEYWORDS = [
    "space",
    "time travel",
    "superhero",
    "zombie",
    "heist",
    "revenge",
    "detective",
    "mafia",
    "gangster",
    "spy",
    "sports",
    "ghost",
    "murder",
    "survival",
    "college",
    "alien",
]

PERSON_HINT_WORDS = (
    "director",
    "directed by",
    "filmography",
    "biography",
    "history",
    "bio",
    "career",
    "who is",
    "movies of",
    "films of",
    "movies by",
    "films by",
    "actor",
    "actress",
)


def _norm(text: str) -> str:
    return re.sub(r"[!?.,]+$", "", text.strip().lower()).strip()


def match_greeting(text: str) -> dict | None:
    t = _norm(text)
    if t in GREETING_RESPONSES:
        return {"type": "text", "answer": GREETING_RESPONSES[t]}

    for key, reply in GREETING_RESPONSES.items():
        if re.fullmatch(rf"{re.escape(key)}(\s+there|\s+filmbot|\s+bot)?", t):
            return {"type": "text", "answer": reply}

    if any(w in t for w in HELP_WORDS):
        return {
            "type": "text",
            "answer": (
                "You can ask me anything about movies in plain English. For example:\n"
                "- Type a movie or character name (like 'Pushpa 2' or 'Iron Man')\n"
                "- Type a director or actor name for their history and movies (like 'S. S. Rajamouli' or 'Sukumar')\n"
                "- Ask for an official trailer (like 'RRR trailer')\n"
                "- Ask for recommendations by genre, language, or year (like 'best Telugu thriller movies' or 'comedy movies 2024')\n"
                "- Ask for year-wise lists or box office numbers (like 'list movies in 2024' or 'highest grosser of 2023')"
            ),
        }
    return None


def is_list_query(text: str) -> bool:
    t = text.lower()
    return any(k in t for k in ["list", "table", "all movies", "movies in", "films in"])


def is_boxoffice_query(text: str) -> bool:
    t = text.lower()
    return any(
        k in t
        for k in [
            "box office",
            "collection",
            "highest grosser",
            "top gross",
            "grossers",
            "highest collection",
        ]
    )


def extract_year(text: str) -> int | None:
    m = re.search(r"\b(19|20)\d{2}\b", text)
    return int(m.group(0)) if m else None


def is_trailer_query(text: str) -> bool:
    t = text.lower()
    return "trailer" in t or "teaser" in t


def extract_trailer_title(text: str) -> str | None:
    t = text.strip()
    t = re.sub(r"\b(official|latest|new|movie|film|trailer|teaser|play|watch|show|give|me|of|for|please|the)\b", " ", t, flags=re.I)
    t = re.sub(r"\s+", " ", t).strip()
    return t if t else None


def has_person_hint(text: str) -> bool:
    t = text.lower()
    if any(w in t for w in PERSON_HINT_WORDS):
        return True
    # "<name> movies" / "<name> films" without a year/genre/reco keyword
    if ("movies" in t or "films" in t) and not extract_year(t) and not any(g in t for g in GENRE_ALIASES) and not any(l in t for l in LANGUAGE_MAP):
        return True
    return False


def clean_person_name(text: str) -> str:
    t = re.sub(
        r"\b(tell me about|who is|history of|biography of|bio of|career of|about|director|directed by|actor|actress|filmography|history|biography|bio|career|movies|films|of|by|please)\b",
        " ",
        text,
        flags=re.I,
    )
    return re.sub(r"\s+", " ", t).strip()


def clean_movie_query(text: str) -> str:
    t = re.sub(
        r"\b(tell me about|what is|who is|details of|info on|story of|plot of|summary of|about|character|movie|film)\b",
        " ",
        text,
        flags=re.I,
    )
    return re.sub(r"\s+", " ", t).strip() or text.strip()


def extract_discovery_filters(text: str) -> dict:
    t = text.lower()
    language = None
    for k, code in LANGUAGE_MAP.items():
        if re.search(rf"\b{re.escape(k)}\b", t):
            language = code
            break

    genres: list[str] = []
    for alias, canonical in GENRE_ALIASES.items():
        if re.search(rf"\b{re.escape(alias)}\b", t) and canonical not in genres:
            genres.append(canonical)

    keyword = None
    for kw in TOPIC_KEYWORDS:
        if kw in t:
            keyword = kw
            break

    year = extract_year(t)
    wants_top = any(w in t for w in ("best", "top", "rated", "must watch", "greatest"))
    has_reco_word = any(
        w in t
        for w in (
            "suggest",
            "recommend",
            "recommendation",
            "any",
            "best",
            "top",
            "good",
            "movies like",
            "films like",
            "similar to",
            "watch",
            "feel good",
            "movies about",
            "films about",
        )
    )

    return {
        "language": language,
        "genres": genres,
        "keyword": keyword,
        "year": year,
        "sort_by": "vote_average.desc" if wants_top else "popularity.desc",
        "is_discovery": bool(language or genres or keyword or has_reco_word),
    }


async def build_person_response(p: dict) -> dict | None:
    details, credits = await asyncio.gather(
        person_details(p["id"]),
        person_movie_credits(p["id"]),
    )

    dept = details.get("known_for_department") or p.get("known_for_department") or ""
    crew = credits.get("crew") or []
    cast = credits.get("cast") or []

    directed = [c for c in crew if c.get("job") == "Director"]
    # Deduplicate by tmdb id
    seen_ids: set[int] = set()
    directed_unique = []
    for c in directed:
        cid = c.get("id")
        if cid and cid not in seen_ids:
            seen_ids.add(cid)
            directed_unique.append(c)

    directed_unique.sort(
        key=lambda x: ((x.get("vote_count") or 0) > 0, x.get("popularity") or 0, x.get("vote_count") or 0),
        reverse=True,
    )

    acted_unique = []
    seen_cast: set[int] = set()
    for c in cast:
        cid = c.get("id")
        if cid and cid not in seen_cast:
            seen_cast.add(cid)
            acted_unique.append(c)
    acted_unique.sort(
        key=lambda x: ((x.get("vote_count") or 0) > 0, x.get("popularity") or 0, x.get("vote_count") or 0),
        reverse=True,
    )

    use_directed = bool(directed_unique) and (dept == "Directing" or len(directed_unique) >= len(acted_unique) or len(directed_unique) >= 2)
    movie_list = directed_unique if use_directed else acted_unique
    if not movie_list:
        return None

    name = details.get("name") or p.get("name") or "Unknown"
    bio = (details.get("biography") or "").strip()
    if not bio:
        sample_titles = ", ".join(
            f"{m.get('title')} ({(m.get('release_date') or '')[:4]})"
            if (m.get("release_date") or "")[:4]
            else (m.get("title") or "")
            for m in movie_list[:4]
            if m.get("title")
        )
        role_label = "film director" if use_directed else "film actor"
        place = f" from {details.get('place_of_birth')}" if details.get("place_of_birth") else ""
        bio = f"{name} is a {role_label}{place} with {len(movie_list)} credited movies"
        if sample_titles:
            bio += f", including {sample_titles}."
        else:
            bio += "."

    cards = [to_card(x) for x in movie_list[:12]]
    role_title = f"Movies directed by {name}" if use_directed else f"Movies featuring {name}"

    return {
        "type": "person",
        "title": role_title,
        "person": {
            "id": details.get("id") or p.get("id"),
            "name": name,
            "department": "Director" if use_directed else (dept or "Actor"),
            "birthday": details.get("birthday"),
            "deathday": details.get("deathday"),
            "place_of_birth": details.get("place_of_birth"),
            "biography": bio,
            "profile_url": _profile_url(details.get("profile_path") or p.get("profile_path")),
            "movie_count": len(movie_list),
        },
        "cards": cards,
    }


def _db_search_movies(query: str, limit: int = 6) -> list[dict]:
    db = SessionLocal()
    try:
        like = f"%{query}%"
        rows = (
            db.query(Movie)
            .filter(or_(Movie.title.ilike(like), Movie.overview.ilike(like)))
            .order_by(Movie.vote_count.desc())
            .limit(limit)
            .all()
        )
        return [
            {
                "tmdb_id": m.tmdb_id,
                "title": m.title,
                "year": m.release_year or 0,
                "overview": m.overview or "No summary available yet.",
                "poster_url": (f"https://image.tmdb.org/t/p/w500{m.poster_path}" if m.poster_path else None),
                "rating": float(m.vote_average or 0),
                "votes": int(m.vote_count or 0),
                "source": "DB",
                "trailer_url": None,
                "trailer_official": False,
                "trailer_search_url": None,
                "production_house": None,
            }
            for m in rows
        ]
    finally:
        db.close()


@router.post("/chat")
async def chat(req: ChatRequest):
    msg = req.message.strip()
    if not msg:
        return {"type": "text", "answer": "Type a movie, character, or director to get started."}

    # 1) Friendly greetings and small talk
    greeting = match_greeting(msg)
    if greeting:
        return greeting

    if len(msg) < 2:
        return {"type": "text", "answer": "Type a movie title, character, or director name to search."}

    # 2) Year-based movie list (TABLE)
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
            if items:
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
                return {"type": "table_movies", "title": f"Movies in {year}", "rows": rows}
        finally:
            db.close()

        # Fallback to TMDb discover if local DB doesn't have that year
        results = await discover_movies(year=year, sort_by="popularity.desc", limit=20)
        if results:
            rows = [
                {
                    "tmdb_id": m.get("id"),
                    "movie": m.get("title"),
                    "year": year,
                    "rating": float(m.get("vote_average") or 0),
                    "votes": int(m.get("vote_count") or 0),
                }
                for m in results
                if m.get("id")
            ]
            return {"type": "table_movies", "title": f"Popular movies in {year}", "rows": rows}

        return {"type": "text", "answer": f"No movies found for {year} right now."}

    # 3) Box office (TABLE)
    if is_boxoffice_query(msg):
        if not year:
            return {"type": "text", "answer": "Include a year in your question, like 'highest grosser of 2025'."}

        db = SessionLocal()
        try:
            items = (
                db.query(BoxOffice)
                .filter(BoxOffice.year == year)
                .order_by(BoxOffice.worldwide_gross.desc())
                .all()
            )
            if not items:
                return {"type": "text", "answer": f"No box office numbers are loaded for {year} yet."}

            rows = [{"movie": it.movie.title, "gross": it.worldwide_gross, "currency": it.currency} for it in items]
            return {"type": "table", "title": f"Movies in {year} (Box Office)", "highest_grosser": rows[0], "rows": rows}
        finally:
            db.close()

    # 4) Explicit Trailer query -> Movie card + official trailer metadata
    if is_trailer_query(msg):
        title = extract_trailer_title(msg)
        if not title:
            return {"type": "text", "answer": "Include the movie name, like 'Saaho trailer'."}

        m = await search_movie(title)
        if not m:
            return {"type": "text", "answer": f"Couldn't find '{title}' on TMDb."}

        tinfo = await resolve_official_trailer(m["id"], m.get("title") or title, m.get("original_language"))
        card = to_card(
            m,
            trailer_url=tinfo["trailer_url"],
            trailer_official=tinfo["trailer_official"],
            trailer_search_url=tinfo["trailer_search_url"],
            production_house=tinfo["production_house"],
        )
        return {"type": "cards", "title": f"Trailer: {m.get('title')}", "cards": [card]}

    # 5) Explicit director / person / history query
    if has_person_hint(msg):
        name = clean_person_name(msg)
        if len(name) >= 2:
            p = await search_person(name)
            if p:
                resp = await build_person_response(p)
                if resp:
                    return resp

    # 6) Genre / language / recommendation discovery
    filters = extract_discovery_filters(msg)
    if filters["is_discovery"]:
        gmap = await get_genre_map() if filters["genres"] else {}
        genre_ids = [gmap[g] for g in filters["genres"] if g in gmap]
        kw_id = await search_keyword_id(filters["keyword"]) if filters["keyword"] else None

        if genre_ids or filters["language"] or kw_id or filters["year"]:
            results = await discover_movies(
                genre_ids=genre_ids or None,
                keyword_id=kw_id,
                language=filters["language"],
                year=filters["year"],
                sort_by=filters["sort_by"],
                limit=10,
            )
            if results:
                return {
                    "type": "cards",
                    "title": "Recommended picks",
                    "cards": [to_card(x) for x in results],
                }

        # Fallback to semantic RAG if available
        rag = await rag_recommend_cards(msg, limit=8, enrich_tmdb=True)
        if rag["cards"]:
            return {
                "type": "rag_cards",
                "title": "Recommendations",
                "answer": rag["explanation"],
                "cards": rag["cards"],
                "sources": rag["sources"],
            }

    # 7) Bare name or general question -> compare person vs movie match
    clean_q = clean_movie_query(msg)
    person_task = search_person(clean_q)
    movie_task = search_movie(clean_q)
    p, m = await asyncio.gather(person_task, movie_task)

    if p:
        p_name = (p.get("name") or "").strip().lower()
        q_lower = clean_q.strip().lower()
        p_dept = p.get("known_for_department") or ""
        m_title = (m.get("title") or "").strip().lower() if m else ""

        # Prefer person profile when:
        # - No movie matched, OR
        # - Person is a Director and query matches person name closer/equally, OR
        # - Person's exact name matches and movie title isn't an exact match
        exact_person = p_name == q_lower or q_lower in p_name
        exact_movie = m_title == q_lower
        prefer_person = (
            (not m)
            or (p_dept == "Directing" and not exact_movie)
            or (exact_person and not exact_movie)
            or ((p.get("popularity") or 0) > ((m.get("popularity") or 0) if m else 0) and not exact_movie)
        )

        if prefer_person:
            resp = await build_person_response(p)
            if resp:
                return resp

    # 8) Movie match -> Card with summary + official trailer metadata
    if m:
        tinfo = await resolve_official_trailer(m["id"], m.get("title") or clean_q, m.get("original_language"))
        card = to_card(
            m,
            trailer_url=tinfo["trailer_url"],
            trailer_official=tinfo["trailer_official"],
            trailer_search_url=tinfo["trailer_search_url"],
            production_house=tinfo["production_house"],
        )
        return {"type": "cards", "title": "Movie details", "cards": [card]}

    # 9) Character / keyword / multi-search / local DB fallback
    kw_id = await search_keyword_id(clean_q)
    if kw_id:
        kw_results = await discover_movies(keyword_id=kw_id, limit=6)
        if kw_results:
            return {
                "type": "cards",
                "title": f"Movies matching '{clean_q}'",
                "cards": [to_card(x) for x in kw_results],
            }

    multi = await search_multi(clean_q, limit=6)
    movie_hits = [x for x in multi if x.get("media_type") == "movie"]
    if movie_hits:
        top = movie_hits[0]
        tinfo = await resolve_official_trailer(top["id"], top.get("title") or clean_q, top.get("original_language"))
        cards = [
            to_card(
                top,
                trailer_url=tinfo["trailer_url"],
                trailer_official=tinfo["trailer_official"],
                trailer_search_url=tinfo["trailer_search_url"],
                production_house=tinfo["production_house"],
            )
        ] + [to_card(x) for x in movie_hits[1:4]]
        return {"type": "cards", "title": "Closest matches", "cards": cards}

    db_cards = _db_search_movies(clean_q, limit=5)
    if db_cards:
        return {"type": "cards", "title": "Matches from library", "cards": db_cards}

    rag = await rag_recommend_cards(clean_q, limit=6, enrich_tmdb=True)
    if rag["cards"]:
        return {
            "type": "rag_cards",
            "title": "Closest matches",
            "answer": rag["explanation"],
            "cards": rag["cards"],
            "sources": rag["sources"],
        }

    # Try shorter partial query on TMDb if multi-word
    words = [w for w in clean_q.split() if len(w) > 2]
    if len(words) >= 2:
        partial = await search_movies(" ".join(words[:2]), limit=5)
        if partial:
            return {"type": "cards", "title": "Closest matches", "cards": [to_card(x) for x in partial]}

    # 10) Friendly fallback
    return {
        "type": "text",
        "answer": (
            f"I couldn't find a direct movie, character, or director match for '{msg}'.\n\n"
            "Try asking like:\n"
            "- 'S. S. Rajamouli' or 'Sukumar' (director history and movies)\n"
            "- 'Pushpa 2' or 'Iron Man' (movie card and official trailer)\n"
            "- 'best Telugu thriller movies' or 'comedy movies 2024'"
        ),
    }
