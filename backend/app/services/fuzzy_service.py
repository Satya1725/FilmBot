from rapidfuzz import process, fuzz
from app.db import SessionLocal
from app.models import Movie

def get_all_titles():
    db = SessionLocal()
    try:
        rows = db.query(Movie.title).all()
        return [r[0] for r in rows if r[0]]
    finally:
        db.close()

def fuzzy_movie_match(query: str, threshold: int = 75):
    titles = get_all_titles()
    if not titles:
        return None, []

    best = process.extract(query, titles, scorer=fuzz.WRatio, limit=5)

    matches = [b[0] for b in best if b[1] >= threshold]

    top = matches[0] if matches else None
    return top, matches
