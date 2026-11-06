"""pytest configuration and fixtures for HealthSphere backend tests."""
import os

# Set test environment BEFORE any app imports
os.environ["ENVIRONMENT"] = "development"
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
os.environ["SECRET_KEY"] = "test-secret-key-for-testing-only"
os.environ["DEBUG"] = "true"
os.environ["RATE_LIMIT_ENABLED"] = "false"

import asyncio
from typing import AsyncGenerator, Generator
from unittest.mock import AsyncMock, MagicMock

import pytest
import pytest_asyncio
from faker import Faker
from httpx import ASGITransport, AsyncClient
from sqlalchemy import inspect
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import NullPool

from app.core.config import get_settings, Settings
from app.core.database import Base, get_db
from app.main import create_app

fake = Faker()


@pytest.fixture(scope="function")
async def db_engine():
    """Create a test database engine."""
    import tempfile
    import os
    # Use a temporary file-based database for true isolation
    temp_db = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
    temp_db.close()
    db_path = temp_db.name

    engine = create_async_engine(
        f"sqlite+aiosqlite:///{db_path}",
        connect_args={"check_same_thread": False},
        poolclass=NullPool,
        echo=False,
    )
    async with engine.begin() as conn:
        def create_tables(sync_conn):
            inspector = inspect(sync_conn)
            existing_tables = inspector.get_table_names()
            if not existing_tables:
                Base.metadata.create_all(sync_conn)
        await conn.run_sync(create_tables)
    yield engine
    await engine.dispose()
    # Clean up temp file
    try:
        os.unlink(db_path)
    except OSError:
        pass


@pytest.fixture(scope="function")
async def db_session(db_engine) -> AsyncGenerator[AsyncSession, None]:
    """Create a test database session."""
    async_session = async_sessionmaker(db_engine, class_=AsyncSession, expire_on_commit=False)
    async with async_session() as session:
        yield session


@pytest.fixture(scope="function")
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Create a test client with overridden database dependency."""
    app = create_app()

    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest.fixture
def test_user_data() -> dict:
    """Generate test user data."""
    return {
        "email": fake.email(),
        "password": "TestPass123!",
        "name": fake.name(),
        "role": "patient",
    }


@pytest.fixture
async def registered_user(client: AsyncClient, db_session: AsyncSession, test_user_data: dict) -> dict:
    """Register a test user and return user data with tokens."""
    response = await client.post("/api/v1/auth/register", json=test_user_data)
    assert response.status_code == 201
    data = response.json()
    user_id = data["user"]["id"]

    # Verify the user's email so they can log in
    from app.models.user import User
    from sqlalchemy import select
    result = await db_session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user:
        user.is_verified = True
        await db_session.commit()

    return {
        **test_user_data,
        "id": user_id,
        "access_token": data["tokens"]["access_token"],
        "refresh_token": data["tokens"]["refresh_token"],
    }


@pytest.fixture
def auth_headers(registered_user: dict) -> dict:
    """Create authorization headers for authenticated requests."""
    return {"Authorization": f"Bearer {registered_user['access_token']}"}


@pytest.fixture
def mock_smtp(monkeypatch):
    """Mock SMTP for email sending tests."""
    mock = MagicMock()
    monkeypatch.setattr("aiosmtplib.SMTP", mock)
    return mock


@pytest.fixture
def mock_redis(monkeypatch):
    """Mock Redis for caching tests."""
    mock = AsyncMock()
    monkeypatch.setattr("redis.asyncio.Redis", mock)
    return mock