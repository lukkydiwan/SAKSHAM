import csv
import os
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parent
SNAPSHOT = ROOT / "evaluation/v1/catalog.csv"


def snapshot():
    with SNAPSHOT.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    for row in rows:
        row["id"] = int(row["id"])
        for key in ("roles", "required_skills"):
            row[key] = row[key].split("|")
        for key in ("company", "application_url", "source_url"):
            row[key] = row[key] or None
    return rows


def connect():
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row)


def seed():
    rows = snapshot()
    columns = list(rows[0])
    assignments = ", ".join(f"{key}=excluded.{key}" for key in columns if key != "id")
    with connect() as db:
        db.execute((ROOT / "migrations/001_catalog.sql").read_text())
        with db.cursor() as cur:
            cur.executemany(
                f"INSERT INTO internships ({', '.join(columns)}) VALUES "
                f"({', '.join(['%s'] * len(columns))}) ON CONFLICT (id) DO UPDATE SET {assignments}",
                [[row[k] for k in columns] for row in rows],
            )


def listings():
    with connect() as db:
        return db.execute("SELECT * FROM internships WHERE status IN ('active','demo') ORDER BY id").fetchall()


if __name__ == "__main__":
    seed()
