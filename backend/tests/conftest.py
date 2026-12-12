import asyncio
import os
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from backend.app.core.config import settings
from backend.app.db.base import Base
from backend.app.db.session import get_db
from backend.app.main import app

# Use an isolated test database
TEST_DATABASE_URL = "sqlite+aiosqlite:///./test_wardwise.db"

test_engine = create_async_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False,
)

TestingSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


@pytest_asyncio.fixture(scope="function", autouse=True)
async def setup_test_db():
    # Create all tables in test database
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    # Cleanup after test function
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)



@pytest_asyncio.fixture
async def db_session():
    async with TestingSessionLocal() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def client(db_session: AsyncSession):
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def citizen_headers(client: AsyncClient):
    payload = {
        "email": "test_citizen@wardwise.np",
        "username": "test_citizen",
        "password": "Password123!",
        "full_name": "Test Citizen",
        "ward_number": 4,
        "municipality": "Dhulikhel",
        "role": "citizen",
    }
    # Register or login
    res = await client.post("/api/v1/auth/register", json=payload)
    if res.status_code == 201:
        token = res.json()["access_token"]
    else:
        login_res = await client.post(
            "/api/v1/auth/login",
            json={"email_or_username": payload["username"], "password": payload["password"]},
        )
        token = login_res.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def another_citizen_headers(client: AsyncClient):
    payload = {
        "email": "another_citizen@wardwise.np",
        "username": "another_citizen",
        "password": "Password123!",
        "full_name": "Another Citizen",
        "ward_number": 2,
        "municipality": "Lalitpur",
        "role": "citizen",
    }
    res = await client.post("/api/v1/auth/register", json=payload)
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def admin_headers(client: AsyncClient, db_session: AsyncSession):
    from backend.app.models.user import User, UserRole
    from backend.app.core.security import create_access_token, get_password_hash

    # Create admin user directly in DB
    admin_user = User(
        email="admin@wardwise.np",
        username="test_admin",
        hashed_password=get_password_hash("AdminPass123!"),
        full_name="Admin Officer",
        role=UserRole.MUNICIPALITY_ADMIN,
        ward_number=4,
        municipality="Dhulikhel",
        is_active=True,
    )
    db_session.add(admin_user)
    await db_session.commit()
    await db_session.refresh(admin_user)

    token = create_access_token(
        subject=admin_user.id,
        additional_claims={"role": admin_user.role.value, "username": admin_user.username},
    )
    return {"Authorization": f"Bearer {token}"}



@pytest.fixture(autouse=True)
def _reset_rate_limiter():
    from backend.app.core.rate_limit import rate_limiter

    rate_limiter.reset()
    yield
    rate_limiter.reset()


@pytest_asyncio.fixture
async def make_user(db_session: AsyncSession):
    import uuid as _uuid
    from backend.app.core.security import get_password_hash
    from backend.app.models.user import User, UserRole

    async def _make_user(
        *,
        email: str | None = None,
        username: str | None = None,
        password: str = "StrongPass123!",
        full_name: str = "Test Citizen",
        role: UserRole = UserRole.CITIZEN,
        is_active: bool = True,
        ward_number: int | None = 5,
        municipality: str | None = "Kathmandu",
        language_preference: str = "en",
    ) -> User:
        suffix = _uuid.uuid4().hex[:8]
        user = User(
            email=(email or f"user-{suffix}@wardwise.np").lower(),
            username=username or f"user_{suffix}",
            hashed_password=get_password_hash(password),
            full_name=full_name,
            role=role,
            is_active=is_active,
            ward_number=ward_number,
            municipality=municipality,
            language_preference=language_preference,
        )
        db_session.add(user)
        await db_session.commit()
        await db_session.refresh(user)
        return user

    return _make_user


@pytest_asyncio.fixture
async def make_role_user(make_user):
    from backend.app.models.user import UserRole

    async def _make_role_user(role: UserRole, **kwargs):
        return await make_user(role=role, **kwargs)

    return _make_role_user


@pytest_asyncio.fixture
async def make_admin(make_role_user):
    from backend.app.models.user import UserRole

    async def _make_admin(**kwargs):
        return await make_role_user(UserRole.MUNICIPALITY_ADMIN, **kwargs)

    return _make_admin


@pytest.fixture
def auth_headers():
    from backend.app.core.security import create_access_token

    def _auth_headers(user) -> dict[str, str]:
        token = create_access_token(
            subject=user.id,
            additional_claims={
                "role": user.role.value,
                "username": user.username,
                "tv": user.token_version,
            },
        )
        return {"Authorization": f"Bearer {token}"}

    return _auth_headers
