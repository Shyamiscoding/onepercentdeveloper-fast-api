"""
The FAT part — business logic only.

No FastAPI imports here on purpose: a service doesn't know it's behind HTTP,
so you can call and test it from anywhere (a script, a test, a CLI).
"""

import asyncio
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Rate

# the ONLY columns a client may sort by — never pass their text to order_by
SORTABLE = {"code": Rate.code, "rate": Rate.inr_per_unit}


async def list_rates(
    session: AsyncSession,
    limit: int,
    offset: int,
    min_rate: float = 0,
    q: str | None = None,
    sort: str = "code",
    desc: bool = False,
) -> tuple[list[Rate], int]:
    # fmt: off
    conds = [Rate.inr_per_unit >= min_rate]             # 1. filter by min rate
    if q:
        conds.append(Rate.code.ilike(f"%{q}%"))         # 2. search by code (ignores case)
    column = SORTABLE[sort]                             # 3. safe sort column
    order = column.desc() if desc else column           # 4. sort direction
    stmt = (
        select(Rate)                                    # 5. what back: Rate objects
        .where(*conds)                                  # 6. apply all filters
        .order_by(order, Rate.code)                     # 7. sort, code as tie-breaker
        .limit(limit)                                   # 8. page size
        .offset(offset)                                 # 9. skip earlier pages
    )
    rows = list((await session.scalars(stmt)).all())    # 10. run the query
    total = await session.scalar(                       # 11. total, same filters
        select(func.count()).select_from(Rate).where(*conds)
    )
    # fmt: on
    return rows, total


async def get_rate(session: AsyncSession, code: str) -> float | None:
    row = await session.get(Rate, code.upper())
    return row.inr_per_unit if row else None


async def set_rate(session: AsyncSession, code: str, inr_per_unit: float) -> None:
    row = await session.get(Rate, code.upper())
    if row is None:
        row = Rate(code=code.upper(), inr_per_unit=inr_per_unit)  # insert
    else:
        row.inr_per_unit = inr_per_unit  # update
    session.add(row)  # add() only remembers the change — no I/O, so no await
    await session.commit()


async def delete_rate(session: AsyncSession, code: str) -> bool:
    row = await session.get(Rate, code.upper())
    if row is None:
        return False
    await session.delete(row)
    await session.commit()
    return True


async def convert(session: AsyncSession, amount_inr: float, to: str) -> Decimal:
    row = await session.get(Rate, to.upper())
    if row is None:
        raise KeyError(to)
    return (Decimal(str(amount_inr)) / Decimal(str(row.inr_per_unit))).quantize(Decimal("0.01"))


async def log_hit(count: int):
    await asyncio.sleep(2)  # stand-in for a slow logging service
    print(f"  📝 served {count} rates — logged AFTER the reply")


def paginate(items: list, limit: int, offset: int) -> dict:
    """Pull the repeated SLICING into one plain function."""
    return {
        "items": dict(items[offset : offset + limit]),
        "limit": limit,
        "offset": offset,
        "total": len(items),
    }
