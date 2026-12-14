from sqlalchemy import Column, Connection, MetaData, Table, Uuid
from sqlalchemy.schema import CreateSchema

# Supabase owns auth.users. Its own MetaData keeps create_all and drop_all on the app's tables away from it.
# Reference auth_users.c.id, not a string, for a foreign key to resolve across the two.
auth_users = Table("users", MetaData(), Column("id", Uuid, primary_key=True), schema="auth")


def create_auth_stub(conn: Connection) -> None:
    """Stand in for Supabase's auth.users in a plain Postgres database."""
    conn.execute(CreateSchema("auth", if_not_exists=True))
    auth_users.create(conn, checkfirst=True)
