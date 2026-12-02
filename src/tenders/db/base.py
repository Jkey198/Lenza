"""Engine and session factory."""

from sqlalchemy import JSON, create_engine, event
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool

# JSONB on Postgres, plain JSON elsewhere (SQLite in tests and local runs)
JsonType = JSON().with_variant(JSONB(), "postgresql")


class Base(DeclarativeBase):
    pass


def make_engine(url: str) -> Engine:
    if url.startswith("sqlite"):
        kwargs: dict = {"connect_args": {"check_same_thread": False}}
        if ":memory:" in url or url == "sqlite://":
            # single shared connection, otherwise every session sees an empty in-memory DB
            kwargs["poolclass"] = StaticPool
        engine = create_engine(url, **kwargs)
        event.listen(engine, "connect", _enable_sqlite_fk)
        return engine
    return create_engine(url, pool_pre_ping=True)


def _enable_sqlite_fk(dbapi_conn, _record) -> None:
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False)


class SchemaOutdated(RuntimeError):
    pass


def init_db(engine: Engine) -> None:
    """Create tables directly (local SQLite runs and tests; Postgres uses Alembic).

    create_all never alters existing tables, so a local DB from an older version would
    fail later with obscure SQL errors: detect that and say what to do instead.
    """
    from sqlalchemy import inspect

    from tenders.db import tables  # noqa: F401  (register models)

    Base.metadata.create_all(engine)
    inspector = inspect(engine)
    missing = [
        f"{table.name}.{column.name}"
        for table in Base.metadata.sorted_tables
        for column in table.columns
        if column.name not in {c["name"] for c in inspector.get_columns(table.name)}
    ]
    if missing:
        raise SchemaOutdated(
            f"Локальная база {engine.url.database} создана старой версией и не содержит "
            f"колонок: {', '.join(missing[:6])}{'…' if len(missing) > 6 else ''}. "
            "Укажите новый файл в DATABASE_URL или переименуйте старый — "
            "закупки и демо-профили загрузятся заново."
        )
