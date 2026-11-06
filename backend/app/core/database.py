"""
HealthSphere 2.0 - Database Configuration
Async SQLAlchemy 2.0 setup with connection pooling and session management.
"""
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Optional, Any, List
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import event, text, types
from sqlalchemy.pool import NullPool
from sqlalchemy.dialects.postgresql import JSONB, ARRAY

from app.core.config import get_settings, Settings


class SQLiteCompatibleJSONB(types.TypeDecorator):
    """JSONB type that falls back to JSON for SQLite compatibility."""
    impl = JSONB
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "sqlite":
            return dialect.type_descriptor(types.JSON())
        return dialect.type_descriptor(JSONB())


class SQLiteCompatibleArray(types.TypeDecorator):
    """ARRAY type that falls back to JSON for SQLite compatibility."""
    impl = ARRAY
    cache_ok = True

    def __init__(self, item_type=None, **kwargs):
        if item_type is not None:
            self.item_type = item_type
            # Pass item_type to parent ARRAY constructor
            super().__init__(item_type, **kwargs)
        else:
            super().__init__(**kwargs)

    def load_dialect_impl(self, dialect):
        if dialect.name == "sqlite":
            return dialect.type_descriptor(types.JSON())
        item_type = getattr(self, 'item_type', types.Text)
        return dialect.type_descriptor(ARRAY(item_type))

    def process_bind_param(self, value: Optional[List[Any]], dialect) -> Optional[List[Any]]:
        if value is None:
            return None
        return list(value)

    def process_result_value(self, value: Optional[List[Any]], dialect) -> Optional[List[Any]]:
        if value is None:
            return None
        return list(value)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""
    pass


class DatabaseManager:
    """Manages database engine and session lifecycle."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self._engine: Optional[AsyncEngine] = None
        self._session_factory: Optional[async_sessionmaker[AsyncSession]] = None

    @property
    def engine(self) -> AsyncEngine:
        if self._engine is None:
            self._engine = self._create_engine()
        return self._engine

    @property
    def session_factory(self) -> async_sessionmaker[AsyncSession]:
        if self._session_factory is None:
            self._session_factory = async_sessionmaker(
                self.engine,
                class_=AsyncSession,
                expire_on_commit=False,
                autoflush=False,
                autocommit=False,
            )
        return self._session_factory

    def _create_engine(self) -> AsyncEngine:
        """Create async database engine with connection pooling."""
        if self.settings.is_sqlite:
            # SQLite-specific configuration
            connect_args = {
                "check_same_thread": False,
            }
            poolclass = NullPool
            pool_kwargs = {}
        else:
            # PostgreSQL-specific configuration
            connect_args = {
                "server_settings": {
                    "application_name": "healthsphere",
                    "timezone": "UTC",
                },
                "command_timeout": 60,
            }
            poolclass = NullPool if self.settings.ENVIRONMENT == "testing" else None
            pool_kwargs = {
                "pool_size": self.settings.DATABASE_POOL_SIZE if poolclass is None else None,
                "max_overflow": self.settings.DATABASE_MAX_OVERFLOW if poolclass is None else None,
                "pool_timeout": self.settings.DATABASE_POOL_TIMEOUT if poolclass is None else None,
                "pool_pre_ping": True,
                "pool_recycle": 3600,
            }

        engine = create_async_engine(
            self.settings.DATABASE_URL,
            echo=self.settings.DATABASE_ECHO,
            poolclass=poolclass,
            connect_args=connect_args,
            **pool_kwargs,
        )

        # PostgreSQL timezone is configured through asyncpg server_settings above.
        # Avoid a synchronous DBAPI cursor listener with asyncpg's adapted cursor.

        return engine

    @asynccontextmanager
    async def session(self) -> AsyncGenerator[AsyncSession, None]:
        """Provide a transactional scope for a series of operations."""
        async with self.session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()

    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        """FastAPI dependency for database session."""
        async with self.session_factory() as session:
            try:
                yield session
            finally:
                await session.close()

    async def health_check(self) -> bool:
        """Check database connectivity."""
        try:
            async with self.engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            return True
        except Exception:
            return False

    async def close(self) -> None:
        """Close database engine and all connections."""
        if self._engine:
            await self._engine.dispose()
            self._engine = None
            self._session_factory = None

    async def create_tables(self) -> None:
        """Create all tables (use Alembic for production)."""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def drop_tables(self) -> None:
        """Drop all tables (use with caution)."""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)


# Global database manager instance
_db_manager: Optional[DatabaseManager] = None


def get_db_manager() -> DatabaseManager:
    """Get or create the global database manager."""
    global _db_manager
    if _db_manager is None:
        _db_manager = DatabaseManager(get_settings())
    return _db_manager


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency for database session."""
    db_manager = get_db_manager()
    async with db_manager.session_factory() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_database() -> None:
    """Initialize database on application startup."""
    db_manager = get_db_manager()
    # Verify connection
    healthy = await db_manager.health_check()
    if not healthy:
        raise RuntimeError("Database connection failed on startup")


async def close_database() -> None:
    """Close database on application shutdown."""
    global _db_manager
    if _db_manager:
        await _db_manager.close()
        _db_manager = None