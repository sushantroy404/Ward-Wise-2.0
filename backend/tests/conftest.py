"""Pytest fixtures for Person 2 (Communities & Engagement) isolated backend tests."""

from __future__ import annotations

import sys
from pathlib import Path
from collections.abc import Generator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.api.v1 import communities, events, explore, notifications, search  # noqa: E402
from app.models import community as _community_models  # noqa: E402, F401
from app.models import event as _event_models  # noqa: E402, F401
from app.models import notification as _notification_models  # noqa: E402, F401
from app.services.p2_contracts import (  # noqa: E402
    Base,
    StubNotificationDispatcher,
    StubPostService,
    get_db,
    get_notification_dispatcher,
    get_post_service,
)


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def stub_posts() -> StubPostService:
    return StubPostService()


@pytest.fixture()
def stub_dispatcher() -> StubNotificationDispatcher:
    return StubNotificationDispatcher()


@pytest.fixture()
def client(
    db_session: Session,
    stub_posts: StubPostService,
    stub_dispatcher: StubNotificationDispatcher,
) -> Generator[TestClient, None, None]:
    app = FastAPI(title="WardWise P2 Test App")
    for r in (
        communities.router,
        events.router,
        explore.router,
        search.router,
        notifications.router,
    ):
        app.include_router(r, prefix="/api/v1")

    def _override_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_post_service] = lambda: stub_posts
    app.dependency_overrides[get_notification_dispatcher] = lambda: stub_dispatcher

    with TestClient(app) as test_client:
        yield test_client


def auth_headers(user_id: str, name: str, role: str = "citizen") -> dict[str, str]:
    return {"X-User-Id": user_id, "X-User-Name": name, "X-User-Role": role}
