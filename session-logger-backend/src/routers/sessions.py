"""Surf sessions."""

from typing import Annotated
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, status
from sqlmodel.ext.asyncio.session import AsyncSession

from auth import current_user
from clients import get_http
from clients.registry import build_clients
from db import get_session
from models import SurfSession, SurfSessionCreate
from services.log_session import log_session

router = APIRouter(prefix="/sessions")


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_session(
    form: SurfSessionCreate,
    user_id: Annotated[UUID, Depends(current_user)],
    db_session: Annotated[AsyncSession, Depends(get_session)],
    http: Annotated[httpx.AsyncClient, Depends(get_http)],
) -> SurfSession:
    """Log a session with its station readings."""
    return await log_session(form, db_session, build_clients(http), user_id)
