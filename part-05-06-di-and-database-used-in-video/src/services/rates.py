"""
The FAT part — business logic only.

No FastAPI imports here on purpose: a service doesn't know it's behind HTTP,
so you can call and test it from anywhere (a script, a test, a CLI).
"""

import asyncio
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Rate


def all_rates(session: Session) -> dict[str, float]:
    rows = session.scalars(select(Rate)).all()
    return {r.code: r.inr_per_unit for r in rows}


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
