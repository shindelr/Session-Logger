import pytest

LOCAL_URL = "postgresql+asyncpg://postgres:postgres@127.0.0.1:54322/postgres"
REMOTE_URL = "postgresql+asyncpg://postgres:secret@db.example.com:5432/postgres"


def test_local_url_is_allowed(monkeypatch: pytest.MonkeyPatch) -> None:
    """A local database needs no opt-in."""
    from db import database_url

    monkeypatch.setenv("DATABASE_URL", LOCAL_URL)
    monkeypatch.delenv("APP_ENV", raising=False)

    assert database_url() == LOCAL_URL


def test_remote_url_is_allowed_in_production(monkeypatch: pytest.MonkeyPatch) -> None:
    """A remote database works when APP_ENV is production."""
    from db import database_url

    monkeypatch.setenv("DATABASE_URL", REMOTE_URL)
    monkeypatch.setenv("APP_ENV", "production")

    assert database_url() == REMOTE_URL


def test_remote_url_is_refused_outside_production(monkeypatch: pytest.MonkeyPatch) -> None:
    """A remote database without APP_ENV=production is refused."""
    from db import database_url

    monkeypatch.setenv("DATABASE_URL", REMOTE_URL)
    monkeypatch.delenv("APP_ENV", raising=False)

    with pytest.raises(RuntimeError):
        database_url()
