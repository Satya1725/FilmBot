import os, requests
import asyncio
import random
import httpx
from dotenv import load_dotenv

load_dotenv()
TMDB_API_KEY = os.getenv("TMDB_API_KEY")
TMDB_BASE_URL = os.getenv("TMDB_BASE_URL", "https://api.themoviedb.org/3")

TMDB_TOKEN = os.getenv("TMDB_TOKEN")
if not TMDB_TOKEN:
    raise RuntimeError("TMDB_TOKEN is missing. Put it in backend/.env (Read Access Token)")

TMDB_BASE = "https://api.themoviedb.org/3"

HEADERS = {
    "Authorization": f"Bearer {TMDB_TOKEN}",
    "Content-Type": "application/json;charset=utf-8",
}

# Better timeouts: connect can be slow, read can be normal
TIMEOUT = httpx.Timeout(connect=20.0, read=30.0, write=20.0, pool=20.0)

# Limits: avoid opening too many sockets
LIMITS = httpx.Limits(max_connections=20, max_keepalive_connections=10)


async def tmdb_get(client: httpx.AsyncClient, path: str, params: dict | None = None, retries: int = 4):
    """
    Robust GET with retry/backoff for:
      - ConnectTimeout / ReadTimeout
      - 429 rate limit
      - 5xx errors
    """
    url = f"{TMDB_BASE}{path}"

    for attempt in range(retries):
        try:
            r = await client.get(url, headers=HEADERS, params=params)
            # handle rate limit
            if r.status_code == 429:
                # TMDb may send Retry-After
                retry_after = r.headers.get("Retry-After")
                wait = float(retry_after) if retry_after else (1.5 * (attempt + 1))
                await asyncio.sleep(wait)
                continue

            r.raise_for_status()
            return r.json()

        except (httpx.ConnectTimeout, httpx.ReadTimeout, httpx.NetworkError) as e:
            # exponential backoff + jitter
            if attempt == retries - 1:
                raise
            wait = (2 ** attempt) + random.uniform(0, 0.4)
            await asyncio.sleep(wait)

        except httpx.HTTPStatusError:
            # retry only server errors
            if 500 <= r.status_code < 600 and attempt < retries - 1:
                wait = (2 ** attempt) + random.uniform(0, 0.4)
                await asyncio.sleep(wait)
                continue
            raise


async def discover_movies_by_year(client: httpx.AsyncClient, year: int, page: int, sort_by: str = "popularity.desc"):
    params = {
        "language": "en-US",
        "sort_by": sort_by,
        "page": page,
        "primary_release_year": year,
        "include_adult": "false",
        "include_video": "false",
    }
    return await tmdb_get(client, "/discover/movie", params=params)



async def movie_details(client: httpx.AsyncClient, movie_id: int):
    return await tmdb_get(client, f"/movie/{movie_id}", params={"language": "en-US"})


async def movie_credits(client: httpx.AsyncClient, movie_id: int):
    return await tmdb_get(client, f"/movie/{movie_id}/credits")


async def movie_keywords(client: httpx.AsyncClient, movie_id: int):
    return await tmdb_get(client, f"/movie/{movie_id}/keywords")


async def trending(client: httpx.AsyncClient, window: str = "week"):
    return await tmdb_get(client, f"/trending/movie/{window}")

def search_tmdb(query: str, limit: int = 5) -> list[dict]:
    """
    Last-resort fallback: ask TMDB directly. Returns [] (never raises)
    if no API key is configured, so callers can treat "no key set" the
    same as "no results" instead of crashing the request.
    """
    if not TMDB_API_KEY:
        return []
 
    resp = requests.get(
        f"{TMDB_BASE_URL}/search/movie",
        params={
            "api_key": TMDB_API_KEY,
            "query": query,
            "include_adult": "false",
        },
        timeout=5,
    )
    resp.raise_for_status()
    data = resp.json()
    return data.get("results", [])[:limit]
