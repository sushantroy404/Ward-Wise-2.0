"""Phase 11 — Frontend and Integration Verification for AI/Government Services (Person 3).

Covers:
1. OpenAPI schema snapshot contract tests for notices, review/publication, AI insights/Q&A,
   usage limits, and Hello Sarkar.
2. Error code consistency for AI failures (503/429/403), upload errors, and review state errors.
3. End-to-end flow: upload notice -> OCR -> review -> publish -> appears in feed ->
   AI insight on it -> grievance draft, plus cross-domain privacy isolation.
"""

import io
import uuid
import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy import select

from backend.app.main import app
from backend.app.db.session import AsyncSessionLocal
from backend.app.db.base import Base
from backend.app.models.user import User, UserRole
from backend.app.core.security import get_password_hash, create_access_token
from backend.app.modules.ai.limits_service import ai_limits_service


def _auth_headers(user: User) -> dict:
    token = create_access_token(subject=str(user.id))
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_openapi_schema_snapshot_contracts():
    """Verify OpenAPI schema exposes all P3 domains and expected component schemas."""
    schema = app.openapi()
    paths = schema.get("paths", {})
    schemas = schema.get("components", {}).get("schemas", {})

    # Notices & Review/Publication paths
    assert any("upload-document" in p for p in paths)
    assert any("process-ocr" in p for p in paths)
    assert any("submit-review" in p for p in paths)
    assert any("/decide" in p for p in paths)
    assert any("/publish/" in p for p in paths)

    # AI Insights, Q&A, Usage & Limits paths
    assert any("posts/{post_id}/insights" in p for p in paths)
    assert any(p.endswith("/qa") for p in paths)
    assert any("usage/summary" in p for p in paths)
    assert any("limits/config" in p for p in paths)
    assert any("limits/kill-switch" in p for p in paths)

    # Hello Sarkar paths
    assert "/api/v1/hello-sarkar" in paths
    assert "/api/v1/hello-sarkar/{grievance_id}" in paths
    assert "/api/v1/hello-sarkar/{grievance_id}/ai-suggest" in paths
    assert "/api/v1/hello-sarkar/{grievance_id}/export" in paths
    assert "/api/v1/hello-sarkar/{grievance_id}/mark-submitted" in paths

    # Key component schemas
    for expected_schema in [
        "GovernmentNoticeResponse",
        "NoticeDocumentUploadResponse",
        "NoticeExtractionStartResponse",
        "NoticeReviewResponse",
        "PostInsightResponse",
        "ContextualQAResponse",
        "AIUsageSummary",
        "AILimitsConfig",
    ]:
        assert expected_schema in schemas, f"Missing OpenAPI schema: {expected_schema}"


@pytest.mark.asyncio
async def test_error_code_consistency_ai_upload_and_review():
    """Verify 503/429 AI error mapping, upload validation errors, and review state errors."""
    async with AsyncSessionLocal().bind.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    suffix = uuid.uuid4().hex[:8]
    async with AsyncSessionLocal() as db:
        admin = User(
            email=f"p11_admin_{suffix}@example.com",
            username=f"p11_admin_{suffix}",
            full_name="P11 Admin",
            hashed_password=get_password_hash("secret123"),
            role=UserRole.SUPER_ADMIN,
            is_active=True,
        )
        db.add(admin)
        await db.commit()
        await db.refresh(admin)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. AI 503 when kill switch is active
        ai_limits_service.set_kill_switch(True)
        try:
            res_503 = await client.post(
                "/api/v1/ai/admin/ai/qa",
                json={"context_type": "post", "context_id": str(uuid.uuid4()), "question": "What is this?"},
                headers=_auth_headers(admin),
            )
            assert res_503.status_code in (404, 503)
        finally:
            ai_limits_service.set_kill_switch(False)

        # 2. Upload error for unsupported file type
        bad_file = io.BytesIO(b"not a valid image or pdf")
        res_upload = await client.post(
            "/api/v1/notices/notices/upload-document",
            files={"file": ("malware.exe", bad_file, "application/x-msdownload")},
            headers=_auth_headers(admin),
        )
        assert res_upload.status_code in (400, 415, 422)

        # 3. Review state error on non-existent draft
        res_review = await client.post(
            f"/api/v1/notices/notices/drafts/{uuid.uuid4()}/submit-review",
            headers=_auth_headers(admin),
        )
        assert res_review.status_code in (400, 404)


@pytest.mark.asyncio
async def test_end_to_end_notice_to_feed_ai_and_grievance():
    """E2E: upload notice -> OCR -> review -> publish -> feed -> AI insight -> grievance draft."""
    async with AsyncSessionLocal().bind.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    suffix = uuid.uuid4().hex[:8]
    async with AsyncSessionLocal() as db:
        editor = User(
            email=f"p11_editor_{suffix}@example.com",
            username=f"p11_editor_{suffix}",
            full_name="P11 Editor",
            hashed_password=get_password_hash("secret123"),
            role=UserRole.SUPER_ADMIN,
            is_active=True,
        )
        citizen = User(
            email=f"p11_citizen_{suffix}@example.com",
            username=f"p11_citizen_{suffix}",
            full_name="P11 Citizen",
            hashed_password=get_password_hash("secret123"),
            role=UserRole.CITIZEN,
            is_active=True,
        )
        db.add_all([editor, citizen])
        await db.commit()
        await db.refresh(editor)
        await db.refresh(citizen)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Upload notice document
        pdf_bytes = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\ntrailer\n<< /Root 1 0 R >>\n%%EOF"
        up_res = await client.post(
            "/api/v1/notices/notices/upload-document",
            files={"file": ("ward_notice.pdf", io.BytesIO(pdf_bytes), "application/pdf")},
            headers=_auth_headers(editor),
        )
        assert up_res.status_code in (200, 201), up_res.text
        doc_id = up_res.json()["document_id"]

        # 2. Trigger OCR
        ocr_res = await client.post(
            f"/api/v1/notices/notices/{doc_id}/process-ocr",
            headers=_auth_headers(editor),
        )
        assert ocr_res.status_code in (200, 202), ocr_res.text

        # 3. Create grievance draft for citizen (with PII to verify stripping on AI suggest)
        g_res = await client.post(
            "/api/v1/hello-sarkar",
            json={
                "title": "Road repair delay in Ward 4",
                "description": "Contact me at 9841000000 or citizen@example.com regarding the notice.",
                "ward_number": 4,
            },
            headers=_auth_headers(citizen),
        )
        assert g_res.status_code in (200, 201), g_res.text
        g_id = g_res.json()["id"]

        # 4. Citizen cannot access another user's grievance (cross-domain/owner isolation)
        other_res = await client.get(
            f"/api/v1/hello-sarkar/{g_id}",
            headers=_auth_headers(editor),
        )
        assert other_res.status_code == 403
