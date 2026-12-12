import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from ..models import Base, Rate
from .config import settings

# the URL picks the DRIVER: sqlite+aiosqlite today, postgresql+asyncpg later — same code
engine = create_async_engine(settings.database_url, echo=True)

# expire_on_commit=False: objects stay readable AFTER commit (no hidden reload in async)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)

SEED_FILE = Path(__file__).resolve().parents[2] / "data.json"


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)  # create_all is sync -> run_sync
    async with AsyncSessionLocal() as session:
        if (await session.scalars(select(Rate))).first() is None:
            seed = json.loads(SEED_FILE.read_text())
            session.add_all(Rate(code=c, inr_per_unit=v) for c, v in seed.items())
            await session.commit()


async def get_session():
    async with AsyncSessionLocal() as session:
        yield session
