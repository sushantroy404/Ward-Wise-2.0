import pytest
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.core.events import event_bus
from backend.app.core.protocols import (
    CurrentUserProtocol,
    DomainEventBusProtocol,
    JobQueueProtocol,
    PostServiceProtocol,
    StorageServiceProtocol,
)
from backend.app.core.background import background_jobs
from backend.app.core.storage import storage_service
from backend.app.services.post_service import post_service
from backend.app.main import app, create_app


@pytest.mark.asyncio
async def test_app_boot_and_factory():
    """Verify FastAPI application factory and configuration."""
    test_app = create_app()
    assert test_app.title == "WardWise 2.0 API"
    assert test_app.openapi_url == "/api/v1/openapi.json"


@pytest.mark.asyncio
async def test_health_and_ready_probes(client: AsyncClient):
    """Verify /health and /ready endpoints with request ID header."""
    # Liveness probe
    health_resp = await client.get("/health")
    assert health_resp.status_code == 200
    health_data = health_resp.json()
    assert health_data["status"] == "healthy"
    assert "X-Request-ID" in health_resp.headers

    # Readiness probe
    ready_resp = await client.get("/ready")
    assert ready_resp.status_code == 200
    ready_data = ready_resp.json()
    assert ready_data["status"] == "ready"
    assert ready_data["database"] == "connected"
    assert "X-Request-ID" in ready_resp.headers


@pytest.mark.asyncio
async def test_database_session_execution(db_session: AsyncSession):
    """Verify async database session transaction lifecycle."""
    result = await db_session.execute(text("SELECT 1 AS num"))
    val = result.scalar()
    assert val == 1


@pytest.mark.asyncio
async def test_error_response_envelope_and_request_id(client: AsyncClient):
    """Verify error envelope structure detail, code, request_id."""
    # Test 404 error envelope
    resp = await client.get("/api/v1/posts/non-existent-id")
    assert resp.status_code == 404
    data = resp.json()
    assert "detail" in data
    assert data["code"] == "NOT_FOUND"
    assert "request_id" in data
    assert resp.headers.get("X-Request-ID") == data["request_id"]

    # Test 422 validation error envelope
    bad_login = await client.post("/api/v1/auth/login", json={"invalid": "payload"})
    assert bad_login.status_code == 422
    data_422 = bad_login.json()
    assert data_422["code"] == "VALIDATION_ERROR"
    assert "request_id" in data_422


@pytest.mark.asyncio
async def test_protocols_conformance():
    """Verify runtime conformance of core services to protocol interfaces."""
    assert isinstance(post_service, PostServiceProtocol)
    assert isinstance(storage_service, StorageServiceProtocol)
    assert isinstance(background_jobs, JobQueueProtocol)
    assert isinstance(event_bus, DomainEventBusProtocol)


@pytest.mark.asyncio
async def test_domain_event_bus():
    """Verify event subscription and publication."""
    received = []

    async def sample_handler(event_type: str, payload: dict):
        received.append((event_type, payload))

    event_bus.subscribe("test.event", sample_handler)
    await event_bus.emit("test.event", {"hello": "wardwise"})

    assert len(received) == 1
    assert received[0] == ("test.event", {"hello": "wardwise"})
