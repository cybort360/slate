import os
from collections.abc import Generator

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    pass


def get_database_url() -> str:
    return normalize_database_url(os.getenv("DATABASE_URL", "sqlite:///./.local-storage/slate.db"))


def normalize_database_url(database_url: str) -> str:
    if database_url.startswith("postgres://"):
        return database_url.replace("postgres://", "postgresql+psycopg://", 1)
    if database_url.startswith("postgresql://"):
        return database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return database_url


def is_sqlite_url(database_url: str) -> bool:
    return database_url.startswith("sqlite")


def should_create_tables(database_url: str) -> bool:
    default_value = "true" if is_sqlite_url(database_url) else "false"
    return os.getenv("AUTO_CREATE_TABLES", default_value).lower() in {"1", "true", "yes"}


def create_database_engine(database_url: str) -> Engine:
    normalized_url = normalize_database_url(database_url)
    connect_args = {"check_same_thread": False} if is_sqlite_url(normalized_url) else {}
    return create_engine(normalized_url, connect_args=connect_args, pool_pre_ping=True)


engine = create_database_engine(get_database_url())
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def configure_database(database_url: str) -> None:
    global engine, SessionLocal

    engine = create_database_engine(normalize_database_url(database_url))
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def init_database(seed: bool = True) -> None:
    from backend.app import models
    from backend.app.migrations import run_migrations
    from backend.app.seed import seed_demo_data

    if should_create_tables(str(engine.url)):
        Base.metadata.create_all(bind=engine)
        run_migrations(engine)
    elif seed:
        return

    if seed:
        with SessionLocal() as db:
            seed_demo_data(db)


def get_db() -> Generator[Session, None, None]:
    with SessionLocal() as db:
        yield db
