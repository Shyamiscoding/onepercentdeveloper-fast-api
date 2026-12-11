import json
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from ..models import Base, Rate

engine = create_engine(
    "sqlite:///rates.db",
    echo=True,
    connect_args={"check_same_thread": False},
)

SEED_FILE = Path(__file__).resolve().parents[2] / "data.json"


def init_db() -> None:
    Base.metadata.create_all(engine)  # was SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        if session.scalars(select(Rate)).first() is None:  # was session.exec(select(Rate))
            seed = json.loads(SEED_FILE.read_text())
            session.add_all(Rate(code=c, inr_per_unit=v) for c, v in seed.items())
            session.commit()


def get_session():
    with Session(engine) as session:
        yield session
