import csv
import io
from typing import Optional

from fastapi import APIRouter, Query
from fastapi.responses import StreamingResponse

from app.db import SessionLocal
from app.models import Movie, BoxOffice
from app.services.tmdb_service import movie_details

router = APIRouter()

@router.get("/boxoffice/bootstrap/{year}")
async def bootstrap_boxoffice_year(
    year: int,
    limit: int = Query(50, ge=1, le=500),
    fetch_revenue: bool = Query(True),
    currency: str = Query("USD"),
):
    """
    1) Pull movies from DB for that year (top by vote_count)
    2) Optionally fetch TMDb revenue per movie
    3) Upsert into box_office table
    4) Return a CSV file download
    """

    db = SessionLocal()
    try:
        movies = (
            db.query(Movie)
            .filter(Movie.release_year == year)
            .order_by(Movie.vote_count.desc())
            .limit(limit)
            .all()
        )

        if not movies:
            return {"message": f"No movies found in DB for year {year}. Ingest TMDb first."}

        rows = []

        for m in movies:
            gross = 0.0
            source = "tmdb_revenue"

            if fetch_revenue:
                try:
                    d = await movie_details(m.tmdb_id)
                    gross = float(d.get("revenue") or 0)
                except Exception:
                    gross = 0.0
                    source = "tmdb_revenue_failed"

            # Upsert into BoxOffice
            exists = (
                db.query(BoxOffice)
                .filter(BoxOffice.year == year, BoxOffice.movie_tmdb_id == m.tmdb_id)
                .first()
            )

            if exists:
                exists.worldwide_gross = gross
                exists.currency = currency
                exists.source = source
            else:
                db.add(
                    BoxOffice(
                        year=year,
                        movie_tmdb_id=m.tmdb_id,
                        worldwide_gross=gross,
                        currency=currency,
                        source=source,
                    )
                )

            rows.append({
                "year": year,
                "tmdb_id": m.tmdb_id,
                "title": m.title,
                "worldwide_gross": gross,
                "currency": currency,
                "source": source,
            })

        db.commit()

        # Build CSV in memory
        buffer = io.StringIO()
        writer = csv.DictWriter(
            buffer,
            fieldnames=["year", "tmdb_id", "title", "worldwide_gross", "currency", "source"]
        )
        writer.writeheader()
        writer.writerows(rows)
        buffer.seek(0)

        filename = f"boxoffice_{year}.csv"
        return StreamingResponse(
            iter([buffer.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    finally:
        db.close()
