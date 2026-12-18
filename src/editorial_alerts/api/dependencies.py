from collections.abc import Generator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from editorial_alerts.core.connections.database import DatabaseConnection

db = DatabaseConnection()


def init_database() -> None:
    global db
    if not db.has_engine():
        db = DatabaseConnection()
    db.create_tables()


def close_database() -> None:
    db.close()


def get_session() -> Generator[Session, None, None]:
    yield from db.get_session()


SessionDep = Annotated[Session, Depends(get_session)]
