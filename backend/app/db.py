import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./filmbot.db")

connect_args = {}

# SQLite needs this, Postgres does not
if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}
    engine = create_engine(
        DATABASE_URL,
        connect_args=connect_args,
        future=True,
    )
else:
    # Postgres (recommended pooling settings)
    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True,   # auto-reconnect if connection drops
        pool_size=5,
        max_overflow=10,
        future=True,
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
Base = declarative_base()