import csv
import os
from datetime import datetime

def ensure_dir(path: str):
    os.makedirs(path, exist_ok=True)

def write_boxoffice_csv(year: int, rows: list[dict], out_dir: str = "data/boxoffice") -> str:
    """
    Creates: data/boxoffice/boxoffice_<year>.csv
    Columns: year,tmdb_id,title,worldwide_gross,currency,source,generated_at
    """
    ensure_dir(out_dir)
    filename = f"boxoffice_{year}.csv"
    filepath = os.path.join(out_dir, filename)

    fieldnames = ["year", "tmdb_id", "title", "worldwide_gross", "currency", "source", "generated_at"]
    generated_at = datetime.utcnow().isoformat()

    with open(filepath, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow({
                "year": year,
                "tmdb_id": r["tmdb_id"],
                "title": r["title"],
                "worldwide_gross": r.get("worldwide_gross", 0),
                "currency": r.get("currency", "USD"),
                "source": r.get("source", "auto-seed"),
                "generated_at": generated_at,
            })

    return filepath
