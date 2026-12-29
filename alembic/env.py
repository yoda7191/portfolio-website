"""
Alembic environment configuration.

This version is configured for:
- FastAPI / SQLAlchemy async models
- PostgreSQL via asyncpg
- Loading DATABASE_URL from app.config.settings
- Using app.models.Base.metadata for autogenerate support
"""

import asyncio
import sys
from logging.config import fileConfig
from pathlib import Path

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import create_async_engine

from alembic import context

# ---------------------------------------------------------------------------
# Make sure the project root is importable.
#
# This file lives in:
#   alembic/env.py
#
# So parents[1] is the project root:
#   website/
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Import application settings and SQLAlchemy base metadata.
# Import models module explicitly so all mapper classes are registered.
import app.models  # noqa: F401
from app.config import settings
from app.models import Base

# ---------------------------------------------------------------------------
# Alembic Config object
# ---------------------------------------------------------------------------
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Use the database URL from your application settings.
# This keeps Alembic and FastAPI pointed at the same PostgreSQL database.
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)

# ---------------------------------------------------------------------------
# Metadata for 'autogenerate' support
# ---------------------------------------------------------------------------
target_metadata = Base.metadata


# ---------------------------------------------------------------------------
# Offline mode
#
# Runs migrations without connecting to the database.
# Useful for generating SQL scripts.
# ---------------------------------------------------------------------------
def run_migrations_offline() -> None:
    """
    Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well. By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string
    to the script output.
    """
    url = config.get_main_option("sqlalchemy.url")

    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


# ---------------------------------------------------------------------------
# Online mode
#
# Runs migrations against a live database connection.
# This version uses an async engine and bridges to sync Alembic operations.
# ---------------------------------------------------------------------------
def do_run_migrations(connection: Connection) -> None:
    """
    Actual migration runner.

    Alembic's migration API is synchronous, so this function is executed
    through SQLAlchemy's async connection.run_sync() bridge.
    """
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """
    Create an async engine and run migrations through connection.run_sync().
    """
    connectable = create_async_engine(
        settings.DATABASE_URL,
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """
    Run migrations in 'online' mode.

    Because this project uses async SQLAlchemy / asyncpg,
    we run the async migration helper inside asyncio.run().
    """
    asyncio.run(run_async_migrations())


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
