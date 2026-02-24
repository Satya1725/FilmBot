import os
from fastapi import APIRouter
from fastapi.responses import FileResponse
from app.db import SessionLocal
from app.models import Movie, BoxOffice
from app.services.boxoffice_csv_service import write_boxoffice_csv

router = APIRouter()

@router.get("/movies/by-year/{year}")
def movies_by_year(
    year: int,
    limit: int = 200,
    seed_boxoffice: bool = True,
    generate_csv: bool = True
):
    """
    When called:
    1) returns movies in DB for that year
    2) (optional) seeds box_office rows with gross=0 for those movies (if not present)
    3) (optional) generates a CSV in backend/data/boxoffice/boxoffice_<year>.csv

    Query params:
      - seed_boxoffice=true/false
      - generate_csv=true/false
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

        movie_rows = [
            {"tmdb_id": m.tmdb_id, "title": m.title, "year": m.release_year}
            for m in movies
        ]

        # Seed box_office with zeros so chat works immediately
        seeded = 0
        if seed_boxoffice:
            existing_ids = {
                x[0]
                for x in db.query(BoxOffice.movie_tmdb_id)
                         .filter(BoxOffice.year == year)
                         .all()
            }
            for m in movies:
                if m.tmdb_id not in existing_ids:
                    db.add(BoxOffice(
                        year=year,
                        movie_tmdb_id=m.tmdb_id,
                        worldwide_gross=0.0,
                        currency="USD",
                        source="auto-seed"
                    ))
                    seeded += 1
            db.commit()

        # Generate CSV
        csv_path = None
        if generate_csv:
            # include a gross column so you can fill later
            csv_rows = [{"tmdb_id": r["tmdb_id"], "title": r["title"], "worldwide_gross": 0} for r in movie_rows]
            csv_path = write_boxoffice_csv(year, csv_rows, out_dir="data/boxoffice")

        return {
            "year": year,
            "count": len(movie_rows),
            "seeded_boxoffice_rows": seeded,
            "csv_created": bool(csv_path),
            "csv_path": csv_path,
            "movies": movie_rows,
        }
    finally:
        db.close()




@router.get("/movies/by-year/{year}/csv")
def download_csv(year: int):
    path = f"data/boxoffice/boxoffice_{year}.csv"
    return FileResponse(path, filename=f"boxoffice_{year}.csv", media_type="text/csv")
