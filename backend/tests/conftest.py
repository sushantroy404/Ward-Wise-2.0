import uuid
from collections.abc import Callable, Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.permissions import PlatformRole
from app.core.rate_limit import rate_limiter
from app.core.security import create_access_token, hash_password
from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.models.user import LanguagePreference, User, UserStatus


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
        expire_on_commit=False,
    )
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture(autouse=True)
def _reset_rate_limiter() -> Generator[None, None, None]:
    rate_limiter.reset()
    yield
    rate_limiter.reset()


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def make_user(db_session: Session) -> Callable[..., User]:
    """Factory fixture to create a persisted User with sensible defaults."""

    def _make_user(
        *,
        email: str | None = None,
        password: str = "StrongPass123!",
        display_name: str = "Test Citizen",
        phone: str | None = None,
        ward: str | None = "5",
        municipality: str | None = "Kathmandu Metropolitan City",
        language_preference: str = LanguagePreference.EN,
        role: str | PlatformRole = PlatformRole.USER,
        status: str = UserStatus.ACTIVE,
        email_verified: bool = False,
        phone_verified: bool = False,
    ) -> User:
        role_value = role.value if isinstance(role, PlatformRole) else role
        user = User(
            email=(email or f"user-{uuid.uuid4().hex[:8]}@example.com").lower(),
            phone=phone,
            password_hash=hash_password(password),
            display_name=display_name,
            ward=ward,
            municipality=municipality,
            language_preference=language_preference,
            role=role_value,
            status=status,
            email_verified=email_verified,
            phone_verified=phone_verified,
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)
        return user

    return _make_user


@pytest.fixture()
def make_role_user(make_user: Callable[..., User]) -> Callable[..., User]:
    """Factory fixture to create a User with a specific platform role."""

    def _make_role_user(role: str | PlatformRole, **kwargs) -> User:
        return make_user(role=role, **kwargs)

    return _make_role_user


@pytest.fixture()
def make_admin(make_role_user: Callable[..., User]) -> Callable[..., User]:
    """Factory fixture to create an admin User."""

    def _make_admin(**kwargs) -> User:
        return make_role_user(PlatformRole.ADMIN, **kwargs)

    return _make_admin


@pytest.fixture()
def auth_headers() -> Callable[[User], dict[str, str]]:
    """Helper fixture returning Bearer Authorization headers for a given User."""

    def _auth_headers(user: User) -> dict[str, str]:
        token = create_access_token(
            subject=str(user.id),
            role=user.role,
            token_version=user.token_version,
        )
        return {"Authorization": f"Bearer {token}"}

    return _auth_headers
