from pathlib import Path
from typing import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker

from portfolio_app.core.config import settings

# Resolve database URL
if settings.database_url:
    DATABASE_URL = settings.database_url
else:
    default_db_path = settings.package_root / "portfolio.db"
    DATABASE_URL = f"sqlite:///{default_db_path.as_posix()}"

# Create engine
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, echo=False, connect_args=connect_args)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db() -> Generator:
    """FastAPI dependency for database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Initialize database tables"""
    Base.metadata.create_all(bind=engine)
    migrate_sqlite_schema()


def migrate_sqlite_schema() -> None:
    """Run SQLite schema migrations if needed"""
    if not DATABASE_URL.startswith("sqlite"):
        return

    with engine.begin() as conn:
        # Check if list_items table exists and has tags column
        try:
            columns = conn.execute(text("PRAGMA table_info(list_items)")).fetchall()
            column_names = {str(col[1]) for col in columns}
            if columns and "tags" not in column_names:
                conn.execute(text("ALTER TABLE list_items ADD COLUMN tags TEXT NOT NULL DEFAULT ''"))
        except Exception:
            pass  # Table might not exist yet
