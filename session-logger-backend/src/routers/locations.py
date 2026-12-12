"""Surf spots."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlmodel import col, select
from sqlmodel.ext.asyncio.session import AsyncSession

from db import get_session
from models import Location, LocationRead

router = APIRouter(prefix="/locations")


@router.get("")
async def list_locations(db_session: Annotated[AsyncSession, Depends(get_session)]) -> list[LocationRead]:
    """Every spot, sorted by name."""
    spots = await db_session.exec(select(Location).order_by(col(Location.spot_name)))
    return [LocationRead.model_validate(spot, from_attributes=True) for spot in spots]
