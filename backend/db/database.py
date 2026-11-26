import os
from pathlib import Path

from sqlalchemy import URL, create_engine, event
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


data_dir = Path(os.environ["APPDATA"]) / "Ultron"
data_dir.mkdir(parents=True, exist_ok=True)

database_path = data_dir / "ultron.db"
database_url = URL.create("sqlite", database=str(database_path))


def create_database_engine(*, for_migrations: bool = False):
    db_engine = create_engine(database_url)

    @event.listens_for(db_engine, "connect")
    def initialize_connection(dbapi_connection, connection_record):

        dbapi_connection.isolation_level = None

        cursor = dbapi_connection.cursor()

        try:
            cursor.execute("PRAGMA busy_timeout = 5000")

            cursor.execute("PRAGMA journal_mode = WAL")
            journal_mode = cursor.fetchone()[0]

            if journal_mode.lower() != "wal":
                raise RuntimeError("SQLite could not enable WAL mode")

            cursor.execute("PRAGMA synchronous = NORMAL")

            if for_migrations:
                cursor.execute("PRAGMA foreign_keys = OFF")
            else:
                cursor.execute("PRAGMA foreign_keys = ON")

            cursor.execute("PRAGMA foreign_keys")
            expected = 0 if for_migrations else 1

            if cursor.fetchone()[0] != expected:
                raise RuntimeError("SQLite foreign-key configuration failed")

            try:
                cursor.execute("SELECT json_valid('{}')")
                json_supported = cursor.fetchone()[0] == 1
            except Exception as exc:
                raise RuntimeError(
                    "SQLite JSON validation support is required"
                ) from exc

            if not json_supported:
                raise RuntimeError(
                    "SQLite JSON validation support is required"
                )
        finally:
            cursor.close()

    @event.listens_for(db_engine, "begin")
    def begin_transaction(connection):
        connection.exec_driver_sql("BEGIN")

    return db_engine


engine = create_database_engine()