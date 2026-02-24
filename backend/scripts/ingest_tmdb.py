import asyncio
import json
import sys
import httpx

from app.db import SessionLocal, Base, engine
from app.models import Movie
from app.services.tmdb_service import (
    discover_movies_by_year,
    movie_details,
    movie_credits,
    movie_keywords,
    TIMEOUT,
    LIMITS,
)

Base.metadata.create_all(bind=engine)


def extract_director(credits: dict) -> str | None:
    crew = credits.get("crew", []) or []
    for c in crew:
        if (c.get("job") or "").lower() == "director":
            return c.get("name")
    return None


def top_cast(credits: dict, limit: int = 8) -> list[str]:
    cast = credits.get("cast", []) or []
    names = [c.get("name") for c in cast if c.get("name")]
    return names[:limit]


def extract_keywords(kw: dict) -> list[str]:
    out = []
    for k in (kw.get("keywords") or []):
        name = k.get("name")
        if name:
            out.append(name)
    return out


async def fetch_one_movie(client: httpx.AsyncClient, tmdb_id: int):
    try:
        d = await movie_details(client, tmdb_id)
        credits = await movie_credits(client, tmdb_id)
        kw = await movie_keywords(client, tmdb_id)

        genres = [g["name"] for g in (d.get("genres") or []) if g.get("name")]
        director = extract_director(credits)
        cast_list = top_cast(credits, limit=8)
        keywords = extract_keywords(kw)

        return {
            "tmdb_id": tmdb_id,
            "title": d.get("title"),
            "release_year": int((d.get("release_date") or "0000")[:4] or 0),
            "overview": d.get("overview"),
            "poster_path": d.get("poster_path"),
            "vote_average": d.get("vote_average") or 0,
            "vote_count": d.get("vote_count") or 0,
            "genres_json": json.dumps(genres, ensure_ascii=False),
            "cast_json": json.dumps(cast_list, ensure_ascii=False),
            "director": director,
            "keywords_json": json.dumps(keywords, ensure_ascii=False),
        }

    except Exception as e:
        print(f"[WARN] Failed tmdb_id={tmdb_id}: {type(e).__name__} {e}")
        return None


async def ingest_year(
    year: int,
    max_pages: int | None = None,     # None = ingest all pages TMDb reports (up to 500)
    concurrency: int = 6,
    no_new_pages_stop: int = 25,      # stop if we see 0 new inserts for N consecutive pages (per sort)
):
    """
    More complete ingestion strategy:
    - loops through ALL pages (or max_pages if provided)
    - uses multiple sort orders to reduce missing titles
    - deduplicates by tmdb_id (DB unique)
    """

    db = SessionLocal()
    semaphore = asyncio.Semaphore(concurrency)

    # Multiple sorts to cover different parts of catalogue
    # You can add/remove depending on speed vs completeness
    sort_orders = [
        "popularity.desc",
        "primary_release_date.asc",
        "primary_release_date.desc",
        "revenue.desc",
        "vote_count.desc",
    ]

    async with httpx.AsyncClient(timeout=TIMEOUT, limits=LIMITS) as client:
        try:
            total_inserted_all = 0

            for sort_by in sort_orders:
                print(f"\n=== Ingest {year} using sort_by={sort_by} ===")

                consecutive_zero_new = 0
                page = 1

                # first call to get total_pages
                first = await discover_movies_by_year(client, year, page, sort_by=sort_by)
                total_pages = int(first.get("total_pages") or 0)
                if total_pages <= 0:
                    print(f"[WARN] No pages returned for year {year} sort_by={sort_by}")
                    continue

                # TMDb caps discover pages; keep it safe
                total_pages = min(total_pages, 500)

                # apply user max_pages if provided
                if max_pages is not None:
                    total_pages = min(total_pages, max_pages)

                # process page 1..total_pages
                while page <= total_pages:
                    data = first if page == 1 else await discover_movies_by_year(client, year, page, sort_by=sort_by)
                    results = data.get("results", []) or []
                    if not results:
                        break

                    tmdb_ids = [m["id"] for m in results if m.get("id")]

                    async def bounded_fetch(mid: int):
                        async with semaphore:
                            return await fetch_one_movie(client, mid)

                    fetched = await asyncio.gather(*(bounded_fetch(mid) for mid in tmdb_ids))

                    inserted = 0
                    skipped_exists = 0
                    failed = 0

                    for movie_data in fetched:
                        if not movie_data:
                            failed += 1
                            continue

                        tmdb_id = movie_data["tmdb_id"]

                        exists = db.query(Movie).filter(Movie.tmdb_id == tmdb_id).first()
                        if exists:
                            skipped_exists += 1
                            continue

                        if not movie_data["title"]:
                            movie_data["title"] = next(
                                (m.get("title") for m in results if m.get("id") == tmdb_id),
                                None
                            )

                        db.add(Movie(**movie_data))
                        inserted += 1

                    db.commit()

                    total_inserted_all += inserted

                    print(
                        f"year={year} sort={sort_by} page={page}/{total_pages} "
                        f"inserted={inserted} exists={skipped_exists} failed={failed}"
                    )

                    if inserted == 0:
                        consecutive_zero_new += 1
                    else:
                        consecutive_zero_new = 0

                    # stop early if this sort order isn't producing anything new anymore
                    if consecutive_zero_new >= no_new_pages_stop:
                        print(f"[STOP] No new inserts for {no_new_pages_stop} pages. Moving to next sort order.")
                        break

                    page += 1

            print(f"\n✅ DONE year={year}. Total inserted (across sorts) = {total_inserted_all}")

        finally:
            db.close()


async def main():
    year = int(sys.argv[1])

    # Optional params
    # pages: if omitted -> ingest all pages for each sort (up to 500)
    max_pages = int(sys.argv[2]) if len(sys.argv) > 2 else None

    concurrency = int(sys.argv[3]) if len(sys.argv) > 3 else 6

    await ingest_year(year, max_pages=max_pages, concurrency=concurrency)


if __name__ == "__main__":
    asyncio.run(main())
