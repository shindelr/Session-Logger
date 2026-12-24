import pytest
from sqlalchemy import make_url
from sqlalchemy.pool import NullPool

from local_db import LOCAL_HOSTS, local_url

REMOTE_URL = make_url(local_url("postgres")).set(host="db.example.com").render_as_string(hide_password=False)


@pytest.mark.parametrize("host", sorted(LOCAL_HOSTS))
def test_local_url_is_allowed(monkeypatch: pytest.MonkeyPatch, host: str) -> None:
    """A local database needs no opt-in, including dev.sh's host.docker.internal."""
    from db import database_url

    url = local_url("postgres", host)
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.delenv("APP_ENV", raising=False)

    assert database_url() == url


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


def test_engine_does_not_pool_connections() -> None:
    """Serverless instances must not hold idle connections against the Supabase pooler."""
    from db import engine

    assert isinstance(engine.pool, NullPool)
