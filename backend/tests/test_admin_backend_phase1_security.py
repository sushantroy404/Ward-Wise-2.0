import uuid
import pytest
from httpx import ASGITransport, AsyncClient

from backend.app.core.security import create_access_token, get_password_hash
from backend.app.db.session import AsyncSessionLocal
from backend.app.main import app
from backend.app.models.user import User, UserRole
from backend.app.modules.notices.models import (
    ExtractionResult,
    GovernmentNotice,
    NoticeDocument,
)


def _auth_header(user: User) -> dict[str, str]:
    token = create_access_token(
        subject=user.id,
        additional_claims={"role": user.role.value, "username": user.username},
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_notice_routes_have_correct_prefix_no_duplicate():
    paths = list(app.openapi()["paths"].keys())
    assert "/api/v1/notices" in paths
    assert not any("/notices/notices" in p for p in paths)
    assert "/api/v1/notices/{notice_id}/extraction" in paths
    assert "/api/v1/notices/{notice_id}" in paths


@pytest.mark.asyncio
async def test_extraction_requires_admin_role_and_blocks_citizen():
    uid = uuid.uuid4().hex[:8]
    citizen = User(
        id=f"citizen-{uid}",
        email=f"citizen-{uid}@wardwise.np",
        username=f"citizen_{uid}",
        hashed_password=get_password_hash("password123"),
        full_name="Citizen User",
        role=UserRole.CITIZEN,
        is_active=True,
    )
    admin = User(
        id=f"official-{uid}",
        email=f"official-{uid}@wardwise.np",
        username=f"official_{uid}",
        hashed_password=get_password_hash("password123"),
        full_name="Ward Official",
        role=UserRole.WARD_OFFICIAL,
        is_active=True,
    )
    doc = NoticeDocument(
        id=f"doc-{uid}",
        filename="notice.pdf",
        storage_path=f"notices/{uid}/notice.pdf",
        mime_type="application/pdf",
        file_size_bytes=1234,
        checksum_sha256=f"sha-{uid}",
        uploaded_by_user_id=admin.id,
    )
    notice = GovernmentNotice(
        id=f"notice-{uid}",
        title_nepali="सूचना",
        title_english="Test Notice",
        status="published",
        ward_number=4,
        issuer="Ward 4 Office",
        original_document_id=doc.id,
        published_by_user_id=admin.id,
        is_deleted=False,
    )
    extraction = ExtractionResult(
        id=f"ext-{uid}",
        document_id=doc.id,
        raw_ocr_text="Raw OCR text",
        extraction_warnings=["low_contrast_page_1"],
    )

    async with AsyncSessionLocal() as db:
        db.add_all([citizen, admin, doc, notice, extraction])
        await db.commit()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Unauthenticated -> 401
        unauth_res = await client.get(f"/api/v1/notices/{notice.id}/extraction")
        assert unauth_res.status_code == 401

        # Citizen -> 403
        citizen_res = await client.get(
            f"/api/v1/notices/{notice.id}/extraction",
            headers=_auth_header(citizen),
        )
        assert citizen_res.status_code == 403

        # Authorized admin -> 200
        admin_res = await client.get(
            f"/api/v1/notices/{notice.id}/extraction",
            headers=_auth_header(admin),
        )
        assert admin_res.status_code == 200
        assert admin_res.json()["raw_ocr_text"] == "Raw OCR text"


@pytest.mark.asyncio
async def test_public_notice_listing_returns_only_published_and_detail_works():
    uid = uuid.uuid4().hex[:8]
    creator = User(
        id=f"creator-{uid}",
        email=f"creator-{uid}@wardwise.np",
        username=f"creator_{uid}",
        hashed_password=get_password_hash("password123"),
        full_name="Notice Creator",
        role=UserRole.MUNICIPALITY_ADMIN,
        is_active=True,
    )

    notices = [
        GovernmentNotice(
            id=f"pub-{uid}",
            title_nepali="प्रकाशित",
            title_english=f"Published Notice {uid}",
            status="published",
            ward_number=7,
            issuer="Dhulikhel Municipality",
            published_by_user_id=creator.id,
            is_deleted=False,
        ),
        GovernmentNotice(
            id=f"draft-{uid}",
            title_nepali="मस्यौदा",
            title_english=f"Draft Notice {uid}",
            status="draft",
            ward_number=7,
            issuer="Dhulikhel Municipality",
            published_by_user_id=creator.id,
            is_deleted=False,
        ),
        GovernmentNotice(
            id=f"arch-{uid}",
            title_nepali="संग्रहित",
            title_english=f"Archived Notice {uid}",
            status="archived",
            ward_number=7,
            issuer="Dhulikhel Municipality",
            published_by_user_id=creator.id,
            is_deleted=False,
        ),
        GovernmentNotice(
            id=f"withdrawn-{uid}",
            title_nepali="फिर्ता",
            title_english=f"Withdrawn Notice {uid}",
            status="withdrawn",
            ward_number=7,
            issuer="Dhulikhel Municipality",
            published_by_user_id=creator.id,
            is_deleted=False,
        ),
    ]

    async with AsyncSessionLocal() as db:
        db.add(creator)
        db.add_all(notices)
        await db.commit()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Public listing without status filter
        list_res = await client.get("/api/v1/notices", params={"ward_number": 7})
        assert list_res.status_code == 200
        ids = {item["id"] for item in list_res.json()}
        assert f"pub-{uid}" in ids
        assert f"draft-{uid}" not in ids
        assert f"arch-{uid}" not in ids
        assert f"withdrawn-{uid}" not in ids

        # Attempt to bypass via ?status=draft / archived / withdrawn
        for forbidden_status in ("draft", "archived", "withdrawn", "in_review"):
            bypass_res = await client.get(
                "/api/v1/notices",
                params={"status": forbidden_status, "ward_number": 7},
            )
            assert bypass_res.status_code == 200
            bypass_ids = {item["id"] for item in bypass_res.json()}
            assert f"draft-{uid}" not in bypass_ids
            assert f"arch-{uid}" not in bypass_ids
            assert f"withdrawn-{uid}" not in bypass_ids

        # Existing public notice detail still works
        detail_res = await client.get(f"/api/v1/notices/pub-{uid}")
        assert detail_res.status_code == 200
        assert detail_res.json()["id"] == f"pub-{uid}"
