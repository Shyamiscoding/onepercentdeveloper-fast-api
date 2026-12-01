"""
The FAT part — business logic only.

No FastAPI imports here on purpose: a service doesn't know it's behind HTTP,
so you can call and test it from anywhere (a script, a test, a CLI).
"""

import asyncio
import json
from decimal import Decimal
from pathlib import Path

# the rate table now lives in data.json (sibling of src/) — load it once on startup
DATA_FILE = Path(__file__).resolve().parents[2] / "data.json"
RATES_TO_INR: dict[str, float] = json.loads(DATA_FILE.read_text())


def _save() -> None:
    """Persist the current table back to data.json so edits survive a restart."""
    DATA_FILE.write_text(json.dumps(RATES_TO_INR, indent=4, sort_keys=True) + "\n")


def all_rates() -> dict[str, float]:
    return dict(RATES_TO_INR)


def get_rate(code: str) -> float | None:
    return RATES_TO_INR.get(code.upper())


def set_rate(code: str, inr_per_unit: float) -> None:
    RATES_TO_INR[code.upper()] = inr_per_unit
    _save()


def delete_rate(code: str) -> bool:
    existed = RATES_TO_INR.pop(code.upper(), None) is not None
    if existed:
        _save()
    return existed


def convert(amount_inr: float, to: str) -> Decimal:
    rate = RATES_TO_INR.get(to)
    if rate is None:
        raise KeyError(to)
    return (Decimal(str(amount_inr)) / Decimal(str(rate))).quantize(Decimal("0.01"))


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
