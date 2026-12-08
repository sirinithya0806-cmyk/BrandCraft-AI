import sqlite3
from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import get_settings

settings = get_settings()

# SQLite requires check_same_thread=False when accessed across FastAPI worker threads.
connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}

engine = create_engine(settings.database_url, connect_args=connect_args)


def enable_sqlite_foreign_keys(target_engine: Engine) -> None:
    """Attach a SQLAlchemy connection event to enforce SQLite PRAGMA foreign_keys=ON."""

    @event.listens_for(target_engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        if isinstance(dbapi_connection, sqlite3.Connection):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()


if settings.database_url.startswith("sqlite"):
    enable_sqlite_foreign_keys(engine)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Safe additive column migrations for existing SQLite databases (preserves all existing rows).
ADDITIVE_MIGRATIONS: dict[str, list[tuple[str, str]]] = {
    "projects": [
        ("user_id", "INTEGER REFERENCES users(user_id) ON DELETE CASCADE"),
        ("location", "VARCHAR(200)"),
        ("website_url", "VARCHAR(500)"),
        ("reputation_status", "VARCHAR(60) NOT NULL DEFAULT 'Pending Evaluation'"),
    ],
    "packaging_designs": [
        ("dimensions", "VARCHAR(120)"),
        ("colors", "VARCHAR(200)"),
        ("brand_style", "VARCHAR(100)"),
        ("front_label_copy", "TEXT"),
        ("back_label_copy", "TEXT"),
        ("material_specs", "TEXT"),
    ],
    "website_pages": [
        ("keywords", "JSON"),
        ("page_description", "TEXT"),
    ],
    "competitor_analyses": [
        ("competitors_json", "JSON"),
        ("pricing_comparison", "TEXT"),
        ("opportunities_threats", "JSON"),
        ("recommendations", "JSON"),
        ("verified_facts", "JSON"),
        ("retrieval_date", "DATETIME"),
    ],
    "growth_recommendations": [
        ("category", "VARCHAR(100) NOT NULL DEFAULT 'Brand Strategy'"),
        ("expected_impact", "TEXT"),
        ("status", "VARCHAR(40) NOT NULL DEFAULT 'pending'"),
    ],
    "customer_reviews": [
        ("source_url", "VARCHAR(500)"),
        ("rating", "FLOAT"),
        ("review_date", "VARCHAR(60)"),
    ],
    "sentiment_analyses": [
        ("keywords_positive", "JSON"),
        ("keywords_negative", "JSON"),
        ("complaints", "JSON"),
        ("improvements", "JSON"),
        ("platform_breakdown", "JSON"),
    ],
}


def migrate_sqlite_columns(target_engine: Engine) -> None:
    """Safely add any missing additive columns to existing SQLite tables."""
    if not str(target_engine.url).startswith("sqlite"):
        return

    with target_engine.begin() as conn:
        for table_name, columns in ADDITIVE_MIGRATIONS.items():
            existing_rows = conn.execute(text(f"PRAGMA table_info({table_name})")).fetchall()
            if not existing_rows:
                continue
            existing_cols = {row[1] for row in existing_rows}
            for col_name, col_def in columns:
                if col_name not in existing_cols:
                    conn.execute(
                        text(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_def}")
                    )


def get_db():
    """Yield a SQLAlchemy session per request and ensure it is always closed."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create missing SQLite tables and apply safe additive column migrations."""
    from app import models  # noqa: F401  Ensure all ORM models are registered on Base

    Base.metadata.create_all(bind=engine)
    migrate_sqlite_columns(engine)


def check_db_connection() -> bool:
    """Run a lightweight query to verify database connectivity."""
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return True
