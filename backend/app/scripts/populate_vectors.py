import sys
sys.path.insert(0, "/app")

from app.db import SessionLocal
from app.models import Movie
from app.services.vector_service import ensure_collection, upsert_movie

def populate_all_movies():
    """Load all movies from PostgreSQL into Qdrant vector DB"""
    ensure_collection()
    
    db = SessionLocal()
    try:
        movies = db.query(Movie).all()
        print(f"Found {len(movies)} movies in database")
        
        for i, movie in enumerate(movies, 1):
            # Create searchable text from movie metadata
            text = f"Genre: {movie.genres or 'unknown'}. {movie.title}. {movie.overview or ''}"
            
            payload = {
                "tmdb_id": movie.tmdb_id,
                "title": movie.title,
                "genres": movie.genres,
            }
            
            upsert_movie(
                tmdb_id=movie.tmdb_id,
                text=text,
                payload=payload
            )
            
            if i % 100 == 0:
                print(f"Processed {i}/{len(movies)} movies...")
        
        print(f"✓ Successfully indexed {len(movies)} movies in Qdrant")
    finally:
        db.close()

if __name__ == "__main__":
    populate_all_movies()