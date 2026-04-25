from collections.abc import Iterator

from sqlmodel import Session, SQLModel, create_engine

from pac_simulator.config import settings

settings.db_path.parent.mkdir(parents=True, exist_ok=True)
engine = create_engine(
    f"sqlite:///{settings.db_path}",
    connect_args={"check_same_thread": False},
)


def init_db() -> None:
    # Importing models registers them on SQLModel.metadata.
    from pac_simulator import models  # noqa: F401

    SQLModel.metadata.create_all(engine)


def get_session() -> Iterator[Session]:
    with Session(engine) as session:
        yield session
