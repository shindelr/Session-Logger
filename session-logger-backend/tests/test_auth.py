from collections.abc import Callable
from uuid import UUID, uuid4

import httpx
import pytest
from fastapi import HTTPException

SUPABASE_URL = "https://project.supabase.example"
PUBLISHABLE_KEY = "publishable-key"
TOKEN = "valid-token"
USER_ID = uuid4()


def supabase_auth(request: httpx.Request) -> httpx.Response:
    """Supabase Auth's user endpoint: knows TOKEN, rejects anything else."""
    assert str(request.url) == f"{SUPABASE_URL}/auth/v1/user"
    assert request.headers.get("apikey") == PUBLISHABLE_KEY
    if request.headers.get("authorization") == f"Bearer {TOKEN}":
        return httpx.Response(200, json={"id": str(USER_ID)})
    return httpx.Response(403, json={"error_code": "bad_jwt"})


def supabase_error(request: httpx.Request) -> httpx.Response:
    """Supabase Auth failing."""
    return httpx.Response(500)


def supabase_rate_limited(request: httpx.Request) -> httpx.Response:
    """Supabase Auth rate limiting us."""
    return httpx.Response(429)


def supabase_down(request: httpx.Request) -> httpx.Response:
    """Supabase Auth unreachable."""
    raise httpx.ConnectError("unreachable", request=request)


async def user_for(
    authorization: str | None,
    monkeypatch: pytest.MonkeyPatch,
    supabase: Callable[[httpx.Request], httpx.Response] = supabase_auth,
) -> UUID:
    """Run current_user against the stubbed Supabase."""
    from auth import current_user

    monkeypatch.setenv("SUPABASE_URL", SUPABASE_URL)
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", PUBLISHABLE_KEY)
    async with httpx.AsyncClient(transport=httpx.MockTransport(supabase)) as http:
        return await current_user(authorization, http)


@pytest.mark.asyncio
async def test_valid_token_gives_user_id(monkeypatch: pytest.MonkeyPatch) -> None:
    """Supabase vouches for the token, so its user ID comes back."""
    assert await user_for(f"Bearer {TOKEN}", monkeypatch) == USER_ID


@pytest.mark.asyncio
@pytest.mark.parametrize("authorization", [None, "Bearer wrong-token", TOKEN])
async def test_missing_or_rejected_token_is_401(authorization: str | None, monkeypatch: pytest.MonkeyPatch) -> None:
    """No header, a token Supabase rejects, or a header without Bearer are all 401."""
    with pytest.raises(HTTPException) as error:
        await user_for(authorization, monkeypatch)

    assert error.value.status_code == 401


@pytest.mark.asyncio
@pytest.mark.parametrize("supabase", [supabase_error, supabase_rate_limited, supabase_down])
async def test_unavailable_supabase_is_503(
    supabase: Callable[[httpx.Request], httpx.Response], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Supabase erroring, rate limiting or unreachable is a 503."""
    with pytest.raises(HTTPException) as error:
        await user_for(f"Bearer {TOKEN}", monkeypatch, supabase)

    assert error.value.status_code == 503
