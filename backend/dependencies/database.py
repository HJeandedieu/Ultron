from collections.abc import Generator

from sqlalchemy.orm import Session

from db.database import engine

def get_database_session() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session