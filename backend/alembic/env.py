"""
HealthSphere 2.0 - Alembic Environment
Database migration environment configuration.
"""
import sys
from logging.config import fileConfig
from pathlib import Path

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

# Add backend to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from app.core.config import get_settings
from app.core.database import Base

# Import all models to register them with Base.metadata
from app.models import user  # noqa: F401
from app.models import family  # noqa: F401
from app.models import medical  # noqa: F401
from app.models import medication  # noqa: F401
from app.models import document  # noqa: F401
from app.models import symptom  # noqa: F401
from app.models import wellness  # noqa: F401
from app.models import appointment  # noqa: F401
from app.models import emergency  # noqa: F401
from app.models import notification  # noqa: F401
from app.models import audit  # noqa: F401

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Set the database URL from settings
settings = get_settings()
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)

# target_metadata for 'autogenerate' support
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
        include_schemas=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    """Run migrations with a connection."""
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
        include_schemas=True,
        render_as_batch=False,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    """Run migrations in 'online' mode with async engine."""
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


# Check for offline mode via x-argument
cmd_opts = context.get_x_argument(as_dictionary=True)
is_offline = cmd_opts.get("offline", "false").lower() == "true" or context.is_offline_mode()

if is_offline:
    run_migrations_offline()
else:
    import asyncio
    asyncio.run(run_migrations_online())