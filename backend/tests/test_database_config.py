from backend.app.database import normalize_database_url, should_create_tables


def test_postgres_url_uses_psycopg_driver() -> None:
    url = "postgres://user:password@example.neon.tech/slate?sslmode=require"

    assert normalize_database_url(url) == (
        "postgresql+psycopg://user:password@example.neon.tech/slate?sslmode=require"
    )


def test_sqlalchemy_postgres_url_uses_psycopg_driver() -> None:
    url = "postgresql://user:password@example.neon.tech/slate?sslmode=require"

    assert normalize_database_url(url) == (
        "postgresql+psycopg://user:password@example.neon.tech/slate?sslmode=require"
    )


def test_sqlite_url_keeps_local_table_creation_enabled_by_default(monkeypatch) -> None:
    monkeypatch.delenv("AUTO_CREATE_TABLES", raising=False)

    assert should_create_tables("sqlite:///./slate.db") is True


def test_postgres_url_keeps_table_creation_disabled_by_default(monkeypatch) -> None:
    monkeypatch.delenv("AUTO_CREATE_TABLES", raising=False)

    assert should_create_tables("postgresql+psycopg://user:password@host/slate") is False
