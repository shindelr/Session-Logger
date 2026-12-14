from sqlalchemy import Column, Connection, Table, Uuid
from sqlalchemy.schema import CreateSchema
from sqlmodel import SQLModel

# Supabase owns auth.users. Only the id is mapped, so sessions can reference it.
auth_users = Table("users", SQLModel.metadata, Column("id", Uuid, primary_key=True), schema="auth")


def create_auth_stub(conn: Connection) -> None:
    """Stand in for Supabase's auth.users in a plain Postgres database."""
    conn.execute(CreateSchema("auth", if_not_exists=True))
    auth_users.create(conn, checkfirst=True)
