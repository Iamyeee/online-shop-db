import os
import sys
from pathlib import Path

from sqlalchemy import create_engine

MIGRATIONS_DIR = Path(__file__).resolve().parent.parent / "migrations"


def run_migrations(database_url: str) -> list[str]:
    engine = create_engine(database_url)
    applied_now = []

    with engine.begin() as conn:
        conn.exec_driver_sql(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                filename   VARCHAR(255) PRIMARY KEY,
                applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
            """
        )
        done = {
            row[0]
            for row in conn.exec_driver_sql("SELECT filename FROM schema_migrations")
        }

    for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
        if path.name in done:
            continue
        sql = path.read_text(encoding="utf-8")
        with engine.begin() as conn:
            conn.exec_driver_sql(sql)
            conn.exec_driver_sql(
                "INSERT INTO schema_migrations (filename) VALUES (%s)",
                (path.name,),
            )
        applied_now.append(path.name)
        print(f"applied: {path.name}")

    if not applied_now:
        print("nothing to apply, database is up to date")
    return applied_now


if __name__ == "__main__":
    env_name = "TEST_DATABASE_URL" if "test" in sys.argv[1:] else "DATABASE_URL"
    run_migrations(os.environ[env_name])