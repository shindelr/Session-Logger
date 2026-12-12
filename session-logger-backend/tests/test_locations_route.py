import httpx
import pytest
from sqlmodel import col, select
from sqlmodel.ext.asyncio.session import AsyncSession

from models import Location
from seed.seed import seed


@pytest.mark.asyncio
async def test_lists_spots_by_name(db_session: AsyncSession, api: httpx.AsyncClient) -> None:
    """The form's dropdown gets each spot's database id, sorted by name."""
    await seed(db_session)
    spots = (await db_session.exec(select(Location).order_by(col(Location.spot_name)))).all()

    response = await api.get("/locations")

    assert response.status_code == 200
    assert response.json() == [{"id": spot.id, "spot_name": spot.spot_name} for spot in spots]
