from sqlalchemy import Column, Integer, String, Float, Text, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from app.db import Base

class Movie(Base):
    __tablename__ = "movies"

    tmdb_id = Column(Integer, primary_key=True, index=True)
    title = Column(String(300), nullable=False)
    release_year = Column(Integer, index=True)

    overview = Column(Text)
    poster_path = Column(String(300))

    vote_average = Column(Float)
    vote_count = Column(Integer)

    # ✅ NEW: store richer metadata as JSON strings (simple + portable)
    genres_json = Column(Text)      # e.g. '["Sci-Fi","Drama"]'
    cast_json = Column(Text)        # e.g. '["Actor1","Actor2"]'
    director = Column(String(200))  # e.g. "Christopher Nolan"
    keywords_json = Column(Text)    # e.g. '["time travel","space"]'

class BoxOffice(Base):
    __tablename__ = "box_office"
    id = Column(Integer, primary_key=True)
    year = Column(Integer, index=True, nullable=False)
    movie_tmdb_id = Column(Integer, ForeignKey("movies.tmdb_id"), nullable=False)
    worldwide_gross = Column(Float, nullable=False, default=0.0)
    currency = Column(String(10), nullable=False, default="USD")
    source = Column(String(200), nullable=True)

    __table_args__ = (UniqueConstraint("year", "movie_tmdb_id", name="uq_year_movie"),)
    movie = relationship("Movie")
