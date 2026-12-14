"""URLs for the local Supabase stack, shared by dev, tests and e2e."""

from sqlalchemy import URL

LOCAL_HOSTS = frozenset({"127.0.0.1", "localhost", "host.docker.internal"})


def local_url(database: str, host: str = "127.0.0.1") -> str:
    """URL of a database on local Supabase."""
    url = URL.create("postgresql+asyncpg", "postgres", "postgres", host, 54322, database)
    return url.render_as_string(hide_password=False)
