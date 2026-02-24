import os
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.dialects.postgresql import insert as pg_insert

# IMPORTANT: import your Base + models so Base.metadata has all tables
from app.db import Base
import app.models  # noqa: F401  (ensures models are registered)

SQLITE_URL = os.getenv("SQLITE_URL", "sqlite:///./filmbot.db")
POSTGRES_URL = os.getenv("POSTGRES_URL")  # required

if not POSTGRES_URL:
    print("Error: POSTGRES_URL environment variable is not set.")
    raise RuntimeError("POSTGRES_URL is required. Example: postgresql+psycopg2://postgres:pass@localhost:5432/filmbot")

sqlite_engine = create_engine(SQLITE_URL, connect_args={"check_same_thread": False})
pg_engine = create_engine(POSTGRES_URL, pool_pre_ping=True)

SQLiteSession = sessionmaker(bind=sqlite_engine, autoflush=False, autocommit=False)
PgSession = sessionmaker(bind=pg_engine, autoflush=False, autocommit=False)


def row_to_dict(row, table):
    # row is RowMapping, table.c has columns
    return {col.name: row[col.name] for col in table.c}


def main():
    # Create tables in Postgres using your SQLAlchemy models
    Base.metadata.create_all(bind=pg_engine)

    s_sqlite = SQLiteSession()
    s_pg = PgSession()

    try:
        total = 0

        for table in Base.metadata.sorted_tables:
            print(f"\n--- Migrating table: {table.name} ---")

            # Read all rows from SQLite
            rows = s_sqlite.execute(select(table)).mappings().all()
            if not rows:
                print("No rows to migrate.")
                continue

            data = [row_to_dict(r, table) for r in rows]

            # Insert into Postgres with conflict ignore (based on PK)
            pk_cols = [c.name for c in table.primary_key.columns] if table.primary_key else []
            if pk_cols:
                stmt = pg_insert(table).values(data)
                stmt = stmt.on_conflict_do_nothing(index_elements=pk_cols)
                result = s_pg.execute(stmt)
            else:
                # If no primary key, do a normal insert
                result = s_pg.execute(table.insert().values(data))

            s_pg.commit()

            inserted = result.rowcount if result.rowcount is not None else 0
            total += inserted
            print(f"Inserted (approx): {inserted} / SQLite rows: {len(data)}")

        print(f"\n✅ Migration finished. Total inserted (approx): {total}")

    finally:
        s_sqlite.close()
        s_pg.close()


if __name__ == "__main__":
    main()