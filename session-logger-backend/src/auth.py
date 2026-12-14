"""Who is calling, according to Supabase Auth."""

import logging
import os
from typing import Annotated
from uuid import UUID

import httpx
from fastapi import Depends, Header, HTTPException, status

from clients import get_http

logger = logging.getLogger(__name__)


async def current_user(
    # Without a default, FastAPI answers a missing header with a 422.
    authorization: Annotated[str | None, Header(default_factory=lambda: None)],
    http: Annotated[httpx.AsyncClient, Depends(get_http)],
) -> UUID:
    """The bearer token's user ID."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED)

    url = f"{os.environ['SUPABASE_URL']}/auth/v1/user"
    headers = {"apikey": os.environ["SUPABASE_PUBLISHABLE_KEY"], "Authorization": authorization}
    try:
        response = await http.get(url, headers=headers)
        if response.status_code in (401, 403):  # a bad token is a 403 bad_jwt
            raise HTTPException(status.HTTP_401_UNAUTHORIZED)
        response.raise_for_status()
    except httpx.HTTPError as e:
        logger.warning("supabase auth unavailable", extra={"reason": str(e)})
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE) from e
    return UUID(response.json()["id"])
