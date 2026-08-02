from dataclasses import dataclass

from sqlalchemy import Engine, inspect, text


@dataclass(frozen=True)
class AdditiveMigration:
    migration_id: str
    columns_by_table: dict[str, dict[str, str]]


MIGRATIONS = [
    AdditiveMigration(
        migration_id="001_mvp_project_version_asset_columns",
        columns_by_table={
            "projects": {
                "owner_user_id": "VARCHAR(36) NOT NULL DEFAULT ''",
                "genre": "VARCHAR(80) NOT NULL DEFAULT ''",
                "visual_style": "VARCHAR(120) NOT NULL DEFAULT ''",
                "aspect_ratio": "VARCHAR(20) NOT NULL DEFAULT '16:9'",
                "storyboard_frame_count": "INTEGER NOT NULL DEFAULT 6",
                "approved_version_id": "VARCHAR(36) NOT NULL DEFAULT ''",
                "published_at": "DATETIME",
            },
            "versions": {
                "storage_mode": "VARCHAR(40) NOT NULL DEFAULT 'local'",
            },
            "assets": {
                "provider": "VARCHAR(80) NOT NULL DEFAULT 'mock'",
                "model": "VARCHAR(120) NOT NULL DEFAULT 'mock-generator'",
                "b2_key": "VARCHAR(500) NOT NULL DEFAULT ''",
            },
        },
    ),
    AdditiveMigration(
        migration_id="002_product_completeness_columns",
        columns_by_table={
            "projects": {
                "archived_at": "DATETIME",
                "deleted_at": "DATETIME",
            },
            "assets": {
                "deleted_at": "DATETIME",
            },
            "users": {
                "plan": "VARCHAR(40) NOT NULL DEFAULT 'demo'",
            },
        },
    ),
]


def run_migrations(engine: Engine) -> None:
    if not str(engine.url).startswith("sqlite"):
        return

    with engine.begin() as connection:
        connection.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS slate_migrations (
                    id VARCHAR(120) PRIMARY KEY,
                    applied_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
        )

    inspector = inspect(engine)

    with engine.begin() as connection:
        applied_ids = {
            row[0]
            for row in connection.execute(text("SELECT id FROM slate_migrations"))
        }

        for migration in MIGRATIONS:
            if migration.migration_id in applied_ids:
                continue

            for table_name, columns in migration.columns_by_table.items():
                if not inspector.has_table(table_name):
                    continue

                existing_columns = {
                    column["name"] for column in inspector.get_columns(table_name)
                }
                for name, definition in columns.items():
                    if name not in existing_columns:
                        connection.execute(
                            text(
                                f"ALTER TABLE {table_name} ADD COLUMN {name} {definition}"
                            )
                        )

            connection.execute(
                text("INSERT INTO slate_migrations (id) VALUES (:migration_id)"),
                {"migration_id": migration.migration_id},
            )
