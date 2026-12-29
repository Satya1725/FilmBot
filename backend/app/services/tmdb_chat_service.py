import os
import re
from urllib.parse import quote_plus
import httpx
from dotenv import load_dotenv

load_dotenv()

TMDB_TOKEN = os.getenv("TMDB_TOKEN")
TMDB_BASE = "https://api.themoviedb.org/3"
IMG_BASE = os.getenv("TMDB_IMAGE_BASE", "https://image.tmdb.org/t/p/w500")
PROFILE_BASE = os.getenv("TMDB_PROFILE_BASE", "https://image.tmdb.org/t/p/w185")

UNOFFICIAL_WORDS = (
    "fan made",
    "fan-made",
    "fanmade",
    "concept",
    "unofficial",
    "reaction",
    "review",
    "breakdown",
    "explained",
    "parody",
    "spoof",
    "mashup",
    "tribute",
    "fake",
    "ai trailer",
    "fan edit",
)


def _headers():
    return {"Authorization": f"Bearer {TMDB_TOKEN}"}


def _poster_url(path: str | None) -> str | None:
    return (IMG_BASE + path) if path else None


def _profile_url(path: str | None) -> str | None:
    return (PROFILE_BASE + path) if path else None


async def tmdb_get(path: str, params: dict | None = None):
    async with httpx.AsyncClient(timeout=25) as client:
        r = await client.get(f"{TMDB_BASE}{path}", headers=_headers(), params=params)
        r.raise_for_status()
        return r.json()


async def search_movie(title: str):
    data = await tmdb_get("/search/movie", {"query": title, "language": "en-US", "page": 1})
    results = data.get("results", [])
    return results[0] if results else None


async def search_movies(title: str, limit: int = 6):
    data = await tmdb_get("/search/movie", {"query": title, "language": "en-US", "page": 1})
    return (data.get("results") or [])[:limit]


async def search_multi(query: str, limit: int = 8):
    data = await tmdb_get("/search/multi", {"query": query, "language": "en-US", "page": 1})
    return (data.get("results") or [])[:limit]


async def movie_details(movie_id: int):
    return await tmdb_get(f"/movie/{movie_id}", {"language": "en-US"})


async def search_person(name: str):
    data = await tmdb_get("/search/person", {"query": name, "language": "en-US", "page": 1})
    results = data.get("results", [])
    if not results:
        return None
    # Prefer exact or directing matches when multiple people share similar names
    q = name.strip().lower()
    exact = [p for p in results if (p.get("name") or "").strip().lower() == q]
    pool = exact if exact else results
    directors = [p for p in pool if p.get("known_for_department") == "Directing"]
    return directors[0] if directors else pool[0]


async def person_details(person_id: int):
    return await tmdb_get(f"/person/{person_id}", {"language": "en-US"})


async def person_movie_credits(person_id: int):
    return await tmdb_get(f"/person/{person_id}/movie_credits", {"language": "en-US"})


async def movie_videos(movie_id: int):
    # Omit language filter so official regional trailers (Telugu, Hindi, Tamil, etc.) are included
    return await tmdb_get(f"/movie/{movie_id}/videos")


def _score_video(v: dict, original_language: str | None = None) -> int:
    name = (v.get("name") or "").lower()
    vtype = (v.get("type") or "").lower()
    official = bool(v.get("official"))
    lang = (v.get("iso_639_1") or "").lower()
    size = int(v.get("size") or 0)

    if any(bad in name for bad in UNOFFICIAL_WORDS):
        return -5000

    score = 0
    if official:
        score += 1000
    if vtype == "trailer":
        score += 500
    elif vtype == "teaser":
        score += 250
    else:
        score += 25

    if "official trailer" in name or "theatrical trailer" in name or "main trailer" in name:
        score += 200
    elif "official" in name:
        score += 100

    if "trailer" in name:
        score += 60

    if original_language and lang == original_language.lower():
        score += 45
    elif lang == "en":
        score += 35

    if size >= 1080:
        score += 20

    return score


def pick_official_trailer(
    videos_json: dict,
    original_language: str | None = None,
) -> dict | None:
    results = videos_json.get("results", [])
    yt = [v for v in results if v.get("site") == "YouTube" and v.get("key")]
    if not yt:
        return None

    ranked = sorted(
        yt,
        key=lambda v: (_score_video(v, original_language), v.get("published_at") or ""),
        reverse=True,
    )
    best = ranked[0]
    best_score = _score_video(best, original_language)
    if best_score < 0:
        return None

    # Require either TMDb's official flag or explicit trailer/teaser metadata
    is_official = bool(best.get("official"))
    vtype = (best.get("type") or "").lower()
    if not is_official and vtype not in ("trailer", "teaser"):
        return None

    return {
        "name": best.get("name"),
        "site": best.get("site"),
        "type": best.get("type"),
        "key": best.get("key"),
        "official": is_official,
        "url": f"https://www.youtube.com/watch?v={best['key']}",
    }


def pick_trailer_url(videos_json: dict, original_language: str | None = None) -> str | None:
    picked = pick_official_trailer(videos_json, original_language=original_language)
    if not picked or not picked.get("official"):
        return None
    return picked["url"]


def build_official_trailer_search_url(title: str, production_house: str | None = None) -> str:
    parts = [title.strip()]
    if production_house:
        parts.append(production_house.strip())
    parts.append("official trailer")
    return f"https://www.youtube.com/results?search_query={quote_plus(' '.join(parts))}"


async def resolve_official_trailer(
    movie_id: int,
    title: str,
    original_language: str | None = None,
) -> dict:
    production_house: str | None = None
    try:
        details = await movie_details(movie_id)
        companies = details.get("production_companies") or []
        if companies:
            production_house = companies[0].get("name")
        if not original_language:
            original_language = details.get("original_language")
    except Exception:
        pass

    trailer_url: str | None = None
    trailer_official = False
    trailer_name: str | None = None

    try:
        vids = await movie_videos(movie_id)
        picked = pick_official_trailer(vids, original_language=original_language)
        if picked and picked.get("official"):
            trailer_url = picked["url"]
            trailer_official = True
            trailer_name = picked.get("name")
    except Exception:
        pass

    search_url = build_official_trailer_search_url(title, production_house)
    return {
        "trailer_url": trailer_url,
        "trailer_official": trailer_official,
        "trailer_name": trailer_name,
        "trailer_search_url": search_url,
        "production_house": production_house,
    }


async def get_genre_map():
    data = await tmdb_get("/genre/movie/list", {"language": "en-US"})
    genres = data.get("genres", [])
    return {g["name"].lower(): g["id"] for g in genres if "name" in g and "id" in g}


async def search_keyword_id(keyword: str) -> int | None:
    data = await tmdb_get("/search/keyword", {"query": keyword, "page": 1})
    results = data.get("results", [])
    return results[0]["id"] if results else None


async def discover_movies(
    genre_id: int | None = None,
    genre_ids: list[int] | None = None,
    keyword_id: int | None = None,
    language: str | None = None,
    year: int | None = None,
    sort_by: str = "popularity.desc",
    limit: int = 10,
):
    params: dict = {"language": "en-US", "sort_by": sort_by, "page": 1}
    if genre_ids:
        params["with_genres"] = ",".join(str(g) for g in genre_ids)
    elif genre_id:
        params["with_genres"] = str(genre_id)
    if keyword_id:
        params["with_keywords"] = str(keyword_id)
    if language:
        params["with_original_language"] = language
    if year:
        params["primary_release_year"] = str(year)
    if sort_by == "vote_average.desc":
        params["vote_count.gte"] = 50
    data = await tmdb_get("/discover/movie", params)
    return (data.get("results") or [])[:limit]


def to_card(
    m: dict,
    trailer_url: str | None = None,
    trailer_official: bool = False,
    trailer_search_url: str | None = None,
    production_house: str | None = None,
) -> dict:
    rd = m.get("release_date") or ""
    year = int(rd[:4]) if re.match(r"^\d{4}-", rd) else 0
    title = m.get("title") or m.get("name") or "Untitled"
    return {
        "tmdb_id": m.get("id"),
        "title": title,
        "year": year,
        "overview": m.get("overview") or "No summary available yet.",
        "poster_url": _poster_url(m.get("poster_path")),
        "rating": m.get("vote_average") or 0,
        "votes": m.get("vote_count") or 0,
        "source": "TMDB",
        "trailer_url": trailer_url,
        "trailer_official": trailer_official,
        "trailer_search_url": trailer_search_url or build_official_trailer_search_url(title, production_house),
        "production_house": production_house,
    }
