from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from ..core.deps import SessionDep
from ..schemas.rates import ConversionRequest, ConversionResult, Currency
from ..services import rates as rate_service

router = APIRouter(prefix="/convert", tags=["Currency conversion"])


@router.get("")
async def convert_query(
    session: SessionDep, amount: Annotated[float, Query(gt=0)] = 1.0, to: Currency = Currency.usd
):
    return {
        "amount_inr": amount,
        "to": to,
        "converted": await rate_service.convert(session, amount, to.value),
    }


@router.post("", response_model=ConversionResult)
async def convert(session: SessionDep, req: ConversionRequest):
    try:
        converted = await rate_service.convert(session, req.amount, req.to.value)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"no rate for {req.to.value}") from None
    return ConversionResult(amount_inr=req.amount, to=req.to, converted=converted)
