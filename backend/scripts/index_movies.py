import json
from app.db import SessionLocal
from app.models import Movie
from app.services.vector_service import ensure_collection, upsert_movie

def safe_list(json_text: str | None) -> list[str]:
    if not json_text:
        return []
    try:
        return json.loads(json_text)
    except Exception:
        return []

def movie_text(m: Movie) -> str:
    genres = ", ".join(safe_list(m.genres_json))
    cast = ", ".join(safe_list(m.cast_json))
    keywords = ", ".join(safe_list(m.keywords_json))
    director = m.director or ""

    return "\n".join([
        f"Title: {m.title}",
        f"Year: {m.release_year}",
        f"Genres: {genres}",
        f"Director: {director}",
        f"Cast: {cast}",
        f"Keywords/Themes: {keywords}",
        f"Overview: {m.overview or ''}",
        "Domain: cinema, film, movie"
    ])

def main():
    ensure_collection()
    db = SessionLocal()
    try:
        movies = db.query(Movie).all()
        for m in movies:
            text = movie_text(m)
            payload = {
                "title": m.title,
                "year": m.release_year,
                "poster_path": m.poster_path,
            }
            upsert_movie(m.tmdb_id, text, payload)
        print(f"Indexed {len(movies)} movies into Qdrant.")
    finally:
        db.close()

if __name__ == "__main__":
    main()
