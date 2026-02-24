import csv
import sys
from app.db import SessionLocal, Base, engine
from app.models import Movie, BoxOffice

Base.metadata.create_all(bind=engine)

"""
CSV supported formats:

Preferred:
year,tmdb_id,worldwide_gross,currency,source

Fallback:
year,title,worldwide_gross,currency,source
"""

def normalize_title(t: str) -> str:
    return " ".join(t.lower().strip().split())

def main(path: str):
    db = SessionLocal()
    try:
        with open(path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)

            for row in reader:
                year = int(row["year"])
                gross = float(row["worldwide_gross"])
                currency = row.get("currency", "USD")
                source = row.get("source")

                movie = None

                # Preferred: match by tmdb_id
                tmdb_id = row.get("tmdb_id")
                if tmdb_id and tmdb_id.strip():
                    movie = db.query(Movie).filter(Movie.tmdb_id == int(tmdb_id)).first()

                # Fallback: match by title
                if movie is None and row.get("title"):
                    title = normalize_title(row["title"])
                    # Loose match in python (works better than exact SQL title match)
                    candidates = db.query(Movie).filter(Movie.release_year == year).all()
                    for c in candidates:
                        if normalize_title(c.title) == title:
                            movie = c
                            break

                if not movie:
                    print(f"Skipping (movie not found in DB): {row.get('title')} / tmdb_id={row.get('tmdb_id')}")
                    continue

                exists = (
                    db.query(BoxOffice)
                    .filter(BoxOffice.year == year, BoxOffice.movie_tmdb_id == movie.tmdb_id)
                    .first()
                )
                if not exists:
                    db.add(
                        BoxOffice(
                            year=year,
                            movie_tmdb_id=movie.tmdb_id,
                            worldwide_gross=gross,
                            currency=currency,
                            source=source,
                        )
                    )

        db.commit()
        print("Import complete.")
    finally:
        db.close()

if __name__ == "__main__":
    main(sys.argv[1])
