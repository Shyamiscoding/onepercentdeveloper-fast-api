import json
from pathlib import Path

from sqlmodel import Session, SQLModel, create_engine, select

from ..models import Rate

# ONE engine for the whole app. The file rates.db is created on first run.
engine = create_engine(
    "sqlite:///rates.db",
    echo=True,  # prints the SQL it runs — nice to show on camera
    connect_args={"check_same_thread": False},  # SQLite + FastAPI threads
)

# reuse the data.json you already have so the table isn't empty on day one
SEED_FILE = Path(__file__).resolve().parents[2] / "data.json"


def init_db() -> None:
    SQLModel.metadata.create_all(engine)  # CREATE TABLE rate ... (only if missing)
    with Session(engine) as session:
        if session.exec(select(Rate)).first() is None:  # only seed an empty table
            seed = json.loads(SEED_FILE.read_text())
            session.add_all(Rate(code=c, inr_per_unit=v) for c, v in seed.items())
            session.commit()


def get_session():
    with Session(engine) as session:
        yield session  # one session per request, closed after the response
