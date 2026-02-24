import os
import re
import httpx
from dotenv import load_dotenv

load_dotenv()

TMDB_TOKEN = os.getenv("TMDB_TOKEN")
TMDB_BASE = "https://api.themoviedb.org/3"
IMG_BASE = os.getenv("TMDB_IMAGE_BASE", "https://image.tmdb.org/t/p/w500")

def _headers():
    return {"Authorization": f"Bearer {TMDB_TOKEN}"}

def _poster_url(path: str | None) -> str | None:
    return (IMG_BASE + path) if path else None

async def tmdb_get(path: str, params: dict | None = None):
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.get(f"{TMDB_BASE}{path}", headers=_headers(), params=params)
        r.raise_for_status()
        return r.json()

async def search_movie(title: str):
    data = await tmdb_get("/search/movie", {"query": title, "language": "en-US", "page": 1})
    results = data.get("results", [])
    return results[0] if results else None

async def search_person(name: str):
    data = await tmdb_get("/search/person", {"query": name, "language": "en-US", "page": 1})
    results = data.get("results", [])
    return results[0] if results else None

async def person_movie_credits(person_id: int):
    return await tmdb_get(f"/person/{person_id}/movie_credits", {"language": "en-US"})

async def movie_videos(movie_id: int):
    return await tmdb_get(f"/movie/{movie_id}/videos", {"language": "en-US"})

def pick_trailer_url(videos_json: dict) -> str | None:
    results = videos_json.get("results", [])
    yt = [v for v in results if v.get("site") == "YouTube"]
    trailers = [v for v in yt if (v.get("type") or "").lower() == "trailer"]
    teasers = [v for v in yt if (v.get("type") or "").lower() == "teaser"]
    pick = trailers[0] if trailers else (teasers[0] if teasers else (yt[0] if yt else None))
    if not pick or not pick.get("key"):
        return None
    return f"https://www.youtube.com/watch?v={pick['key']}"

async def get_genre_map():
    data = await tmdb_get("/genre/movie/list", {"language": "en-US"})
    genres = data.get("genres", [])
    # "science fiction" -> 878
    return {g["name"].lower(): g["id"] for g in genres if "name" in g and "id" in g}

async def search_keyword_id(keyword: str) -> int | None:
    data = await tmdb_get("/search/keyword", {"query": keyword, "page": 1})
    results = data.get("results", [])
    return results[0]["id"] if results else None

async def discover_movies(genre_id: int | None = None, keyword_id: int | None = None):
    params = {"language": "en-US", "sort_by": "popularity.desc", "page": 1}
    if genre_id:
        params["with_genres"] = str(genre_id)
    if keyword_id:
        params["with_keywords"] = str(keyword_id)
    data = await tmdb_get("/discover/movie", params)
    return (data.get("results") or [])[:10]

def to_card(m: dict, trailer_url: str | None = None) -> dict:
    rd = m.get("release_date") or ""
    year = int(rd[:4]) if re.match(r"^\d{4}-", rd) else 0
    return {
        "tmdb_id": m.get("id"),
        "title": m.get("title"),
        "year": year,
        "overview": m.get("overview") or "No description available.",
        "poster_url": _poster_url(m.get("poster_path")),
        "rating": m.get("vote_average") or 0,
        "votes": m.get("vote_count") or 0,
        "source": "TMDB",
        "trailer_url": trailer_url,
    }
