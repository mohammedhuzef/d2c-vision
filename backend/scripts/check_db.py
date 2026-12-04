"""Database connection check script for Supabase PostgreSQL.

Connects to the database using DATABASE_URL from settings (loaded from backend/.env)
and prints the PostgreSQL version.
Never prints, logs, or exposes the DATABASE_URL credentials.
"""

import sys
from pathlib import Path

# Ensure backend package is in python path
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT / "backend"))

from sqlalchemy import create_engine, text
from backend.app.core.config import settings


def main() -> int:
    db_url = settings.DATABASE_URL
    if not db_url:
        print("ERROR: DATABASE_URL is not set or empty in backend/.env")
        return 1

    scheme = db_url.split("://")[0] if "://" in db_url else "unknown"
    print(f"Connecting to database using driver scheme: '{scheme}'...")

    connect_args = {}
    if "postgresql" in db_url:
        connect_args["connect_timeout"] = 10
    else:
        connect_args["check_same_thread"] = False

    try:
        engine = create_engine(
            db_url,
            connect_args=connect_args,
            pool_pre_ping=True,
        )
        with engine.connect() as conn:
            result = conn.execute(text("SELECT version();")).scalar()
            print("Successfully connected to database!")
            print(f"PostgreSQL Version: {result}")

            # Check migrated public tables
            tables = conn.execute(
                text("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' ORDER BY table_name;")
            ).scalars().all()
            if tables:
                print(f"\nMigrated tables in database ({len(tables)} total):")
                for t in tables:
                    print(f"  - {t}")
            else:
                print("\nNo tables found in public schema yet. Run 'alembic upgrade head' to apply migrations.")
        engine.dispose()
        return 0
    except Exception as exc:
        print(f"ERROR: Failed to connect to database: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
