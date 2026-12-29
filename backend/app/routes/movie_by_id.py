import os
import asyncio
import httpx
from fastapi import APIRouter, HTTPException
from app.services.tmdb_chat_service import (
    pick_official_trailer,
    build_official_trailer_search_url,
)

TMDB_TOKEN = os.getenv("TMDB_TOKEN")
TMDB_BASE = "https://api.themoviedb.org/3"
TMDB_IMAGE_BASE = os.getenv("TMDB_IMAGE_BASE", "https://image.tmdb.org/t/p/w500")
TMDB_PROFILE_BASE = os.getenv("TMDB_PROFILE_BASE", "https://image.tmdb.org/t/p/w185")

router = APIRouter()


def poster_url(path: str | None) -> str | None:
    return (TMDB_IMAGE_BASE + path) if path else None


def profile_url(path: str | None) -> str | None:
    return (TMDB_PROFILE_BASE + path) if path else None


def tmdb_headers():
    if not TMDB_TOKEN:
        raise HTTPException(status_code=500, detail="TMDB_TOKEN is missing in environment")
    return {"Authorization": f"Bearer {TMDB_TOKEN}"}


async def tmdb_get(client: httpx.AsyncClient, path: str, params: dict | None = None, retries: int = 3):
    url = f"{TMDB_BASE}{path}"

    last_exc: Exception | None = None
    for attempt in range(retries):
        try:
            r = await client.get(url, headers=tmdb_headers(), params=params)
            r.raise_for_status()
            return r.json()

        except httpx.HTTPStatusError as e:
            status = e.response.status_code

            if status == 429 and attempt < retries - 1:
                await asyncio.sleep(1.0 + attempt)
                last_exc = e
                continue

            raise HTTPException(status_code=status, detail=f"TMDb error: {status}")

        except (httpx.ConnectError, httpx.ReadTimeout, httpx.ConnectTimeout) as e:
            last_exc = e
            if attempt < retries - 1:
                await asyncio.sleep(0.6 * (attempt + 1))
                continue
            raise HTTPException(status_code=503, detail="TMDb unreachable (network/TLS). Try again.")

    raise HTTPException(status_code=503, detail=f"TMDb unreachable. {last_exc!r}")


def pick_directors_and_writers(credits_json: dict):
    crew = credits_json.get("crew", [])
    directors = [p for p in crew if p.get("job") == "Director"]
    writers = [p for p in crew if p.get("department") == "Writing" or p.get("job") in ("Writer", "Screenplay", "Story")]

    def to_person(p):
        return {
            "id": p.get("id"),
            "name": p.get("name"),
            "job": p.get("job"),
            "profile_url": profile_url(p.get("profile_path")),
        }

    seen = set()
    d_out = []
    for d in directors:
        pid = d.get("id")
        if pid in seen:
            continue
        seen.add(pid)
        d_out.append(to_person(d))

    seen = set()
    w_out = []
    for w in writers:
        pid = w.get("id")
        if pid in seen:
            continue
        seen.add(pid)
        w_out.append(to_person(w))

    return d_out, w_out


def pick_cast(credits_json: dict, limit: int = 10):
    cast = (credits_json.get("cast") or [])[:limit]
    return [
        {
            "id": c.get("id"),
            "name": c.get("name"),
            "character": c.get("character"),
            "profile_url": profile_url(c.get("profile_path")),
        }
        for c in cast
    ]


@router.get("/movie/{tmdb_id}/details")
async def movie_details_by_id(tmdb_id: int):
    timeout = httpx.Timeout(connect=10.0, read=20.0, write=20.0, pool=20.0)

    async with httpx.AsyncClient(timeout=timeout) as client:
        details, credits, videos, similar = await asyncio.gather(
            tmdb_get(client, f"/movie/{tmdb_id}", params={"language": "en-US"}),
            tmdb_get(client, f"/movie/{tmdb_id}/credits"),
            # Omit language filter so official regional trailers are included
            tmdb_get(client, f"/movie/{tmdb_id}/videos"),
            tmdb_get(client, f"/movie/{tmdb_id}/similar", params={"language": "en-US", "page": 1}),
        )

    directors, writers = pick_directors_and_writers(credits)
    cast = pick_cast(credits, limit=10)

    original_lang = details.get("original_language")
    picked = pick_official_trailer(videos, original_language=original_lang)
    companies = details.get("production_companies") or []
    production_house = companies[0].get("name") if companies else None
    title = details.get("title") or ""
    trailer_search_url = build_official_trailer_search_url(title, production_house)

    if picked and picked.get("official"):
        trailer = {
            **picked,
            "search_url": trailer_search_url,
            "production_house": production_house,
        }
    else:
        trailer = {
            "name": f"{title} official trailer search",
            "site": "YouTube",
            "type": "Search",
            "key": None,
            "official": False,
            "url": None,
            "search_url": trailer_search_url,
            "production_house": production_house,
        }

    similar_movies = []
    for sm in (similar.get("results") or [])[:12]:
        similar_movies.append({
            "tmdb_id": sm.get("id"),
            "title": sm.get("title"),
            "year": int((sm.get("release_date") or "0000")[:4] or 0),
            "poster_url": poster_url(sm.get("poster_path")),
            "vote_average": sm.get("vote_average") or 0,
        })

    return {
        "found": True,
        "source": "tmdb",
        "movie": {
            "tmdb_id": details.get("id"),
            "title": details.get("title"),
            "tagline": details.get("tagline"),
            "overview": details.get("overview"),
            "release_date": details.get("release_date"),
            "year": int((details.get("release_date") or "0000")[:4] or 0),
            "runtime": details.get("runtime"),
            "genres": [g.get("name") for g in (details.get("genres") or [])],
            "vote_average": details.get("vote_average") or 0,
            "vote_count": details.get("vote_count") or 0,
            "poster_url": poster_url(details.get("poster_path")),
            "backdrop_url": poster_url(details.get("backdrop_path")),
            "production_house": production_house,
            "cast": cast,
            "directors": directors,
            "writers": writers,
            "trailer": trailer,
            "similar": similar_movies,
        },
    }
