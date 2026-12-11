"""Tests for AI Usage Tracking, Quotas, Limits, and Admin Telemetry (Phase 4 Person 3).

Verifies:
1. UsageTrackingProvider decorator automatically limits and logs records.
2. Quota boundary enforcement (per-user daily limits, per-feature daily limits).
3. Concurrent requests under atomic locking (prevents race-condition overspend).
4. Failure logging (error codes recorded even when provider fails).
5. Kill switch toggle blocks all subsequent calls immediately.
6. Privacy / No PII in records: raw prompt/response never saved, only SHA-256 metadata hash.
7. Admin read endpoints for usage summary and user breakdown guarded by permission.
"""

import asyncio
from datetime import datetime, timezone
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.exceptions import ForbiddenException
from backend.app.models.user import User, UserRole
from backend.app.modules.ai.api import require_permission, router as ai_admin_router
from backend.app.modules.ai.fake_provider import FakeProvider
from backend.app.modules.ai.limits_service import (
    AILimitsService,
    AIKillSwitchException,
    AIQuotaExceededException,
    ai_limits_service,
)
from backend.app.modules.ai.models import AIUsageRecord
from backend.app.modules.ai.schemas import CivicQAResponse
from backend.app.modules.ai.tracking_provider import UsageTrackingProvider
from backend.app.modules.ai.usage_schemas import AILimitsConfig


@pytest.mark.asyncio
async def test_usage_tracking_provider_basic_recording(db_session: AsyncSession):
    """Test standard successful invocation is recorded in AIUsageRecord with token metrics."""
    fake = FakeProvider()
    limits = AILimitsService(
        config=AILimitsConfig(
            ai_enabled=True,
            ai_daily_limit_per_user=10000,
            ai_daily_requests_per_user=50,
        )
    )

    tracked_provider = UsageTrackingProvider(
        provider=fake,
        db=db_session,
        user_id="user-123",
        feature="civic_qa",
        limits_service=limits,
    )

    prompt = "How do I get a birth certificate in Ward 4?"
    response = await tracked_provider.generate_text(prompt=prompt)
    assert response is not None
    assert len(response) > 0

    # Verify usage record in DB
    records = (
        (await db_session.execute(select(AIUsageRecord).where(AIUsageRecord.user_id == "user-123")))
        .scalars()
        .all()
    )
    assert len(records) == 1
    rec = records[0]
    assert rec.feature == "civic_qa"
    assert rec.status == "success"
    assert rec.input_tokens > 0
    assert rec.output_tokens > 0
    assert rec.total_tokens == rec.input_tokens + rec.output_tokens
    assert rec.latency >= 0.0
    assert rec.error_code is None


@pytest.mark.asyncio
async def test_privacy_and_no_pii_in_usage_records(db_session: AsyncSession):
    """Verify raw sensitive prompt and output are never stored in AIUsageRecord."""
    fake = FakeProvider()
    limits = AILimitsService()

    tracked_provider = UsageTrackingProvider(
        provider=fake,
        db=db_session,
        user_id="user-pii-check",
        feature="grievance_classification",
        limits_service=limits,
    )

    sensitive_prompt = "My citizen citizenship number is 27-01-78-12345 and phone is 9841234567"
    await tracked_provider.generate_text(prompt=sensitive_prompt)

    record = (
        await db_session.execute(
            select(AIUsageRecord).where(AIUsageRecord.user_id == "user-pii-check")
        )
    ).scalar_one()

    # Raw prompt must NOT be in any column of the model
    record_dict = {c.name: getattr(record, c.name) for c in record.__table__.columns}
    for col, val in record_dict.items():
        if isinstance(val, str):
            assert "27-01-78-12345" not in val, f"Found sensitive PII in column {col}"
            assert "9841234567" not in val, f"Found sensitive phone number in column {col}"

    # Metadata hash should be populated as SHA-256 hex string (64 characters)
    assert record.metadata_hash is not None
    assert len(record.metadata_hash) == 64


@pytest.mark.asyncio
async def test_global_kill_switch(db_session: AsyncSession):
    """Verify global kill switch stops AI invocation immediately before provider call."""
    fake = FakeProvider()
    limits = AILimitsService(config=AILimitsConfig(ai_enabled=True))
    tracked_provider = UsageTrackingProvider(
        provider=fake,
        db=db_session,
        user_id="user-kill-test",
        feature="civic_qa",
        limits_service=limits,
    )

    # 1. Works when enabled
    await tracked_provider.generate_text("Hello Ward 4")
    assert len(fake.call_history) == 1

    # 2. Toggle kill switch
    limits.set_kill_switch(False)
    with pytest.raises(AIKillSwitchException) as exc:
        await tracked_provider.generate_text("Another question")
    assert "disabled" in str(exc.value.detail).lower()

    # Provider should NOT have received the second call
    assert len(fake.call_history) == 1

    # 3. Restore kill switch
    limits.set_kill_switch(True)
    await tracked_provider.generate_text("After restore")
    assert len(fake.call_history) == 2


@pytest.mark.asyncio
async def test_per_user_and_per_feature_quota_boundaries(db_session: AsyncSession):
    """Test boundary checks for user token/request quota and feature token/request quota."""
    fake = FakeProvider()
    # Tight limits: 50 tokens or 2 requests per user
    limits = AILimitsService(
        config=AILimitsConfig(
            ai_enabled=True,
            ai_daily_limit_per_user=100,
            ai_daily_requests_per_user=2,
            ai_feature_limits={
                "tight_feature": {"daily_token_limit": 100, "daily_request_limit": 2}
            },
        )
    )

    tracked = UsageTrackingProvider(
        provider=fake,
        db=db_session,
        user_id="quota-user",
        feature="tight_feature",
        limits_service=limits,
    )

    # First call: OK
    await tracked.generate_text("Call 1")
    # Second call: OK
    await tracked.generate_text("Call 2")

    # Third call should hit request quota
    with pytest.raises(AIQuotaExceededException) as exc:
        await tracked.generate_text("Call 3")
    assert "quota exceeded" in str(exc.value.detail).lower() or "limit reached" in str(exc.value.detail).lower()


@pytest.mark.asyncio
async def test_failure_is_still_recorded_with_error_code(db_session: AsyncSession):
    """Test that when the underlying AI provider raises an exception, the failure is recorded with error code."""
    failing_fake = FakeProvider(should_fail=True)
    limits = AILimitsService()

    tracked = UsageTrackingProvider(
        provider=failing_fake,
        db=db_session,
        user_id="fail-test-user",
        feature="notice_ocr",
        limits_service=limits,
    )

    with pytest.raises(RuntimeError):
        await tracked.generate_text("Notice extraction prompt")

    # Check database telemetry record
    records = (
        (await db_session.execute(select(AIUsageRecord).where(AIUsageRecord.user_id == "fail-test-user")))
        .scalars()
        .all()
    )
    assert len(records) == 1
    rec = records[0]
    assert rec.status == "error"
    assert rec.error_code == "RuntimeError"
    assert rec.output_tokens == 0
    assert rec.input_tokens > 0


@pytest.mark.asyncio
async def test_atomic_concurrent_quota_enforcement(db_session: AsyncSession):
    """Test that concurrent requests respect the atomic lock and do not exceed limits."""
    fake = FakeProvider()
    # Allow at most 3 requests
    limits = AILimitsService(
        config=AILimitsConfig(
            ai_enabled=True,
            ai_daily_limit_per_user=100000,
            ai_daily_requests_per_user=3,
        )
    )

    async def make_request(idx: int):
        tracked = UsageTrackingProvider(
            provider=fake,
            db=db_session,
            user_id="concurrent-user",
            feature="civic_qa",
            limits_service=limits,
        )
        return await tracked.generate_text(f"Prompt {idx}")

    # Launch 6 concurrent requests
    results = await asyncio.gather(
        *(make_request(i) for i in range(6)),
        return_exceptions=True,
    )

    successes = [r for r in results if isinstance(r, str)]
    failures = [r for r in results if isinstance(r, AIQuotaExceededException)]

    # Exactly 3 succeed and 3 fail due to atomic limits
    assert len(successes) == 3
    assert len(failures) == 3


@pytest.mark.asyncio
async def test_admin_read_endpoints_and_permissions(
    client: AsyncClient,
    db_session: AsyncSession,
    admin_headers: dict,
    citizen_headers: dict,
):
    """Verify require_permission('ai.usage.read') guards admin usage endpoints."""
    from backend.app.main import app
    if not any(getattr(r, "path", "").startswith("/admin/ai") for r in app.routes):
        app.include_router(ai_admin_router)

    # 1. Citizen cannot read AI usage summary (403)
    resp_citizen = await client.get("/admin/ai/usage/summary", headers=citizen_headers)
    assert resp_citizen.status_code == 403

    # 2. Admin can read AI usage summary (200)
    resp_admin = await client.get("/admin/ai/usage/summary", headers=admin_headers)
    assert resp_admin.status_code == 200
    data = resp_admin.json()["data"]
    assert "total_requests" in data
    assert "total_tokens" in data
    assert "by_feature" in data

    # 3. Admin can read config
    resp_cfg = await client.get("/admin/ai/limits/config", headers=admin_headers)
    assert resp_cfg.status_code == 200
    assert resp_cfg.json()["data"]["ai_enabled"] is True

    # 4. Admin toggles kill switch
    resp_kill = await client.post("/admin/ai/limits/kill-switch?enabled=false", headers=admin_headers)
    assert resp_kill.status_code == 200
    assert resp_kill.json()["data"]["ai_enabled"] is False

    # Reset kill switch for clean environment
    await client.post("/admin/ai/limits/kill-switch?enabled=true", headers=admin_headers)
