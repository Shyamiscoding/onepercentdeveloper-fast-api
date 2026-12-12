"""/rates — Part 03's CRUD and live rate, now THIN: read the request, call a service, return."""

from typing import Annotated, Literal

import httpx
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status

from ..core.config import Settings, get_settings
from ..core.deps import HttpClientDep, PageParams, ProviderDep, SessionDep, require_api_key
from ..schemas.rates import Currency, RateIn, RatePage, RatePublic
from ..services import rates as rate_service
from ..services.rate_provider import RateProviderError, fetch_inr_rates

# prefix applies to EVERY route below — tags are set per route so Swagger groups them
router = APIRouter(prefix="/rates")


@router.get(
    "/live-full",
    response_model=RatePage,
    dependencies=[Depends(require_api_key)],
    tags=["Dependency injection"],
)
async def live_full(page: PageParams, provider: ProviderDep, bg: BackgroundTasks):
    try:
        rates = await provider.inr_rates()
    except RateProviderError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(exc)) from exc
    window = list(rates.items())[page["offset"] : page["offset"] + page["limit"]]
    rows = [RatePublic(code=c, inr_per_unit=r) for c, r in window]
    bg.add_task(rate_service.log_hit, len(rates))
    return RatePage(items=rows, total=len(rates), **page)


@router.get("/search", tags=["Dependency injection"])
async def search(
    page: PageParams,
    client: HttpClientDep,
    min_rate: float = 0,
):
    try:
        rates = await fetch_inr_rates(client, get_settings())
    except RateProviderError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(exc)) from exc
    hits = [(c, r) for c, r in rates.items() if r >= min_rate]
    return rate_service.paginate(hits, page["limit"], page["offset"])


# /live must come before /{code}, or "live" would match the {code} param
@router.get("/live", tags=["Third-party integration"])
async def live_rate(to: Currency = Currency.usd):
    settings = Settings()  # ← same hidden setup as every route below
    # still exactly like Part 03: a NEW client for every call. Stages 2, 3 and 5 fix that.
    async with httpx.AsyncClient() as client:
        try:
            rates = await fetch_inr_rates(client, settings)
        except RateProviderError as exc:
            raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(exc)) from exc
    return {"to": to.value, "inr_per_unit": round(rates[to.value], 2), "source": "live"}


@router.get("", response_model=RatePage, tags=["CRUD operations"])  # GET /rates
async def list_rates(
    session: SessionDep,
    page: PageParams,
    min_rate: Annotated[float, Query(ge=0)] = 0,
    q: str | None = None,
    sort: Literal["code", "rate"] = "code",
    desc: bool = False,
):
    rows, total = await rate_service.list_rates(
        session, page["limit"], page["offset"], min_rate, q, sort, desc
    )
    return RatePage(items=rows, total=total, **page)


@router.get("/{code}", tags=["CRUD operations"])
async def get_rate(session: SessionDep, code: str):
    rate = await rate_service.get_rate(session, code)
    if rate is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "rate not found")
    return {"code": code.upper(), "inr_per_unit": rate}


@router.post("", status_code=status.HTTP_201_CREATED, tags=["CRUD operations"])
async def create_rate(session: SessionDep, rate: RateIn):
    await rate_service.set_rate(session, rate.code, rate.inr_per_unit)
    return rate


@router.put("/{code}", tags=["CRUD operations"])
async def update_rate(session: SessionDep, code: str, rate: RateIn):
    if await rate_service.get_rate(session, code) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "rate not found")
    await rate_service.set_rate(session, code, rate.inr_per_unit)
    return rate


@router.delete("/{code}", status_code=status.HTTP_204_NO_CONTENT, tags=["CRUD operations"])
async def delete_rate(session: SessionDep, code: str):
    if not await rate_service.delete_rate(session, code):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "rate not found")
