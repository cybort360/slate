from sqlalchemy import inspect, text

from backend.app import database


def test_sqlite_migrations_are_recorded(tmp_path) -> None:
    database.configure_database(f"sqlite:///{tmp_path / 'slate-test.db'}")
    database.init_database(seed=False)

    inspector = inspect(database.engine)

    assert inspector.has_table("slate_migrations")

    with database.engine.begin() as connection:
        migration_ids = {
            row[0]
            for row in connection.execute(text("SELECT id FROM slate_migrations"))
        }

    assert "001_mvp_project_version_asset_columns" in migration_ids
