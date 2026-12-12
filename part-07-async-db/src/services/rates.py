"""
The FAT part — business logic only.

No FastAPI imports here on purpose: a service doesn't know it's behind HTTP,
so you can call and test it from anywhere (a script, a test, a CLI).
"""

import asyncio
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import Rate

# the ONLY columns a client may sort by — never pass their text to order_by
SORTABLE = {"code": Rate.code, "rate": Rate.inr_per_unit}


def list_rates(
    session: Session,
    limit: int,
    offset: int,
    min_rate: float = 0,
    q: str | None = None,
    sort: str = "code",
    desc: bool = False,
) -> tuple[list[Rate], int]:
    conds = [Rate.inr_per_unit >= min_rate]
    if q:
        conds.append(Rate.code.ilike(f"%{q}%"))
    column = SORTABLE[sort]
    order = column.desc() if desc else column
    stmt = select(Rate).where(*conds).order_by(order, Rate.code).limit(limit).offset(offset)
    rows = list(session.scalars(stmt).all())
    total = session.scalar(select(func.count()).select_from(Rate).where(*conds))
    return rows, total


def get_rate(session: Session, code: str) -> float | None:
    row = session.get(Rate, code.upper())
    return row.inr_per_unit if row else None


def set_rate(session: Session, code: str, inr_per_unit: float) -> None:
    row = session.get(Rate, code.upper())
    if row is None:
        row = Rate(code=code.upper(), inr_per_unit=inr_per_unit)  # insert
    else:
        row.inr_per_unit = inr_per_unit  # update
    session.add(row)
    session.commit()


def delete_rate(session: Session, code: str) -> bool:
    row = session.get(Rate, code.upper())
    if row is None:
        return False
    session.delete(row)
    session.commit()
    return True


def convert(session: Session, amount_inr: float, to: str) -> Decimal:
    row = session.get(Rate, to.upper())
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
