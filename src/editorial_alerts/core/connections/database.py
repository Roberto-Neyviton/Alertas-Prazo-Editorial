import os
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from sqlalchemy import Connection, Engine, create_engine, event
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session, sessionmaker

from editorial_alerts.core.base.models import Base

PROJECT_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "editorial_alerts.db"
DEFAULT_DB_URL = os.getenv("EDITORIAL_ALERTS_DB_URL", f"sqlite:///{DEFAULT_DB_PATH}")

def _enable_sqlite_foreign_keys(dbapi_connection: Any, _connection_record: Any) -> None:
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


class DatabaseConnection:
    def __init__(self, url: str | URL = DEFAULT_DB_URL, *, echo: bool = False) -> None:
        url_str = str(url)
        is_sqlite = url_str.startswith("sqlite")
        if is_sqlite and url_str.startswith("sqlite:///") and ":memory:" not in url_str:
            db_file = Path(url_str.removeprefix("sqlite:///"))
            db_file.parent.mkdir(parents=True, exist_ok=True)

        connect_args = {"check_same_thread": False} if is_sqlite else {}
        self._engine: Engine | None = create_engine(
            url, echo=echo, connect_args=connect_args
        )
        if is_sqlite:
            event.listen(self._engine, "connect", _enable_sqlite_foreign_keys)

        self._sessionmaker: sessionmaker[Session] | None = sessionmaker(
            bind=self._engine, expire_on_commit=False
        )

    @property
    def engine(self) -> Engine | None:
        return self._engine

    def has_engine(self) -> bool:
        return self._engine is not None

    def create_tables(self) -> None:
        if self._engine is None:
            raise RuntimeError("Database connection is closed")
        # Garante que todas as tabelas estejam registradas no metadata
        import editorial_alerts.core.article.models  # noqa: F401
        import editorial_alerts.core.editorial.models  # noqa: F401
        import editorial_alerts.core.prediction.models  # noqa: F401

        Base.metadata.create_all(self._engine)

    def close(self) -> None:
        if self._engine is not None:
            self._engine.dispose()
            self._engine = None
            self._sessionmaker = None

    @contextmanager
    def connect(self) -> Generator[Connection, None, None]:
        if self._engine is None:
            raise RuntimeError("Database connection is closed")
        with self._engine.begin() as connection:
            yield connection

    @contextmanager
    def session(self) -> Generator[Session, None, None]:
        if self._sessionmaker is None:
            raise RuntimeError("Database connection is closed")
        with self._sessionmaker() as session:
            try:
                yield session
            except Exception:
                session.rollback()
                raise

    def get_session(self) -> Generator[Session, None, None]:
        with self.session() as session:
            yield session