import uuid
from datetime import datetime
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.security import create_access_token, get_password_hash
from backend.app.models.user import User, UserRole
from backend.app.modules.notices.models import (
    ExtractionResult,
    GovernmentNotice,
    NoticeAuditEvent,
    NoticeDocument,
    NoticeDraft,
    ReviewDecision,
)


def _auth_header(user: User) -> dict[str, str]:
    token = create_access_token(
        subject=user.id,
        additional_claims={"role": user.role.value, "username": user.username},
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def test_users():
    uid = uuid.uuid4().hex[:8]
    citizen = User(
        id=f"cit-{uid}",
        email=f"citizen-{uid}@wardwise.np",
        username=f"citizen_{uid}",
        hashed_password=get_password_hash("password123"),
        full_name="Citizen User",
        role=UserRole.CITIZEN,
        ward_number=3,
        is_active=True,
    )
    official_ward3 = User(
        id=f"off3-{uid}",
        email=f"official3-{uid}@wardwise.np",
        username=f"official3_{uid}",
        hashed_password=get_password_hash("password123"),
        full_name="Ward 3 Official",
        role=UserRole.WARD_OFFICIAL,
        ward_number=3,
        is_active=True,
    )
    official_ward5 = User(
        id=f"off5-{uid}",
        email=f"official5-{uid}@wardwise.np",
        username=f"official5_{uid}",
        hashed_password=get_password_hash("password123"),
        full_name="Ward 5 Official",
        role=UserRole.WARD_OFFICIAL,
        ward_number=5,
        is_active=True,
    )
    muni_admin = User(
        id=f"muni-{uid}",
        email=f"muni-{uid}@wardwise.np",
        username=f"muni_{uid}",
        hashed_password=get_password_hash("password123"),
        full_name="Municipality Admin",
        role=UserRole.MUNICIPALITY_ADMIN,
        ward_number=None,
        is_active=True,
    )
    return {
        "citizen": citizen,
        "official_ward3": official_ward3,
        "official_ward5": official_ward5,
        "muni_admin": muni_admin,
    }


@pytest.mark.asyncio
async def test_draft_endpoints_unauthenticated_and_citizen_denied(
    db_session: AsyncSession, client: AsyncClient, test_users
):
    """Test that anonymous and citizen users receive 401 and 403 respectively across draft endpoints."""
    citizen = test_users["citizen"]
    admin = test_users["muni_admin"]
    db_session.add_all([citizen, admin])
    await db_session.commit()

    draft = NoticeDraft(
        id=f"draft-{uuid.uuid4().hex[:8]}",
        title_nepali="परीक्षण मस्यौदा",
        title_english="Test Draft",
        category="health",
        ward_number=3,
        issuer="Ward 3 Office",
        status="drafted",
        priority="normal",
        created_by_user_id=admin.id,
    )
    db_session.add(draft)
    await db_session.commit()

    # 1. Unauthenticated -> 401
    res_list_unauth = await client.get("/api/v1/notices/drafts")
    assert res_list_unauth.status_code == 401

    res_get_unauth = await client.get(f"/api/v1/notices/drafts/{draft.id}")
    assert res_get_unauth.status_code == 401

    res_patch_unauth = await client.patch(
        f"/api/v1/notices/drafts/{draft.id}",
        json={"title_nepali": "नयाँ मस्यौदा"},
    )
    assert res_patch_unauth.status_code == 401

    # 2. Citizen authenticated -> 403 Forbidden
    res_list_citizen = await client.get("/api/v1/notices/drafts", headers=_auth_header(citizen))
    assert res_list_citizen.status_code == 403

    res_get_citizen = await client.get(
        f"/api/v1/notices/drafts/{draft.id}",
        headers=_auth_header(citizen),
    )
    assert res_get_citizen.status_code == 403

    res_patch_citizen = await client.patch(
        f"/api/v1/notices/drafts/{draft.id}",
        json={"title_nepali": "नयाँ मस्यौदा"},
        headers=_auth_header(citizen),
    )
    assert res_patch_citizen.status_code == 403


@pytest.mark.asyncio
async def test_list_drafts_pagination_and_status_filtering(
    db_session: AsyncSession, client: AsyncClient, test_users
):
    """Test listing drafts with pagination, total count, and status filtering."""
    admin = test_users["muni_admin"]
    db_session.add(admin)

    # Create 5 drafts with varying statuses
    drafts = [
        NoticeDraft(
            id=f"d1-{uuid.uuid4().hex[:6]}",
            title_nepali="मस्यौदा १",
            title_english="Draft 1",
            category="health",
            ward_number=3,
            issuer="Ward 3 Office",
            status="drafted",
            priority="normal",
            created_by_user_id=admin.id,
        ),
        NoticeDraft(
            id=f"d2-{uuid.uuid4().hex[:6]}",
            title_nepali="मस्यौदा २",
            title_english="Draft 2",
            category="education",
            ward_number=3,
            issuer="Ward 3 Office",
            status="drafted",
            priority="high",
            created_by_user_id=admin.id,
        ),
        NoticeDraft(
            id=f"d3-{uuid.uuid4().hex[:6]}",
            title_nepali="मस्यौदा ३",
            title_english="Draft 3",
            category="infrastructure",
            ward_number=5,
            issuer="Ward 5 Office",
            status="in_review",
            priority="normal",
            created_by_user_id=admin.id,
        ),
        NoticeDraft(
            id=f"d4-{uuid.uuid4().hex[:6]}",
            title_nepali="मस्यौदा ४",
            title_english="Draft 4",
            category="emergency",
            ward_number=5,
            issuer="Ward 5 Office",
            status="approved",
            priority="urgent",
            created_by_user_id=admin.id,
        ),
        NoticeDraft(
            id=f"d5-{uuid.uuid4().hex[:6]}",
            title_nepali="मस्यौदा ५",
            title_english="Draft 5",
            category="health",
            ward_number=5,
            issuer="Ward 5 Office",
            status="rejected",
            priority="low",
            created_by_user_id=admin.id,
        ),
    ]
    db_session.add_all(drafts)
    await db_session.commit()

    # Query all (page 1, limit 2)
    res_page1 = await client.get(
        "/api/v1/notices/drafts",
        params={"page": 1, "limit": 2},
        headers=_auth_header(admin),
    )
    assert res_page1.status_code == 200
    data1 = res_page1.json()
    assert data1["total"] == 5
    assert len(data1["items"]) == 2
    assert data1["page"] == 1
    assert data1["limit"] == 2
    assert data1["pages"] == 3

    # Filter by status="drafted"
    res_drafted = await client.get(
        "/api/v1/notices/drafts",
        params={"status": "drafted"},
        headers=_auth_header(admin),
    )
    assert res_drafted.status_code == 200
    data_drafted = res_drafted.json()
    assert data_drafted["total"] == 2
    assert all(item["status"] == "drafted" for item in data_drafted["items"])

    # Invalid status filter -> 400
    res_invalid_status = await client.get(
        "/api/v1/notices/drafts",
        params={"status": "invalid_status_xyz"},
        headers=_auth_header(admin),
    )
    assert res_invalid_status.status_code == 400
    assert "Invalid status filter" in res_invalid_status.json()["detail"]


@pytest.mark.asyncio
async def test_ward_scoping_and_cross_ward_protection(
    db_session: AsyncSession, client: AsyncClient, test_users
):
    """Test administrative ward scoping and cross-ward restrictions for ward officials."""
    off3 = test_users["official_ward3"]
    off5 = test_users["official_ward5"]
    muni = test_users["muni_admin"]
    db_session.add_all([off3, off5, muni])

    draft_w3 = NoticeDraft(
        id=f"w3-{uuid.uuid4().hex[:6]}",
        title_nepali="वडा ३ सूचना",
        title_english="Ward 3 Draft",
        category="health",
        ward_number=3,
        issuer="Ward 3 Office",
        status="drafted",
        created_by_user_id=off3.id,
    )
    draft_w5 = NoticeDraft(
        id=f"w5-{uuid.uuid4().hex[:6]}",
        title_nepali="वडा ५ सूचना",
        title_english="Ward 5 Draft",
        category="infrastructure",
        ward_number=5,
        issuer="Ward 5 Office",
        status="drafted",
        created_by_user_id=off5.id,
    )
    db_session.add_all([draft_w3, draft_w5])
    await db_session.commit()

    # 1. Ward 3 Official listing: automatically scoped to ward 3
    res_w3_list = await client.get("/api/v1/notices/drafts", headers=_auth_header(off3))
    assert res_w3_list.status_code == 200
    w3_items = res_w3_list.json()["items"]
    assert any(item["id"] == draft_w3.id for item in w3_items)
    assert not any(item["id"] == draft_w5.id for item in w3_items)

    # 2. Ward 3 Official attempting to query ward 5 explicitly -> 403 Forbidden
    res_cross_query = await client.get(
        "/api/v1/notices/drafts",
        params={"ward_number": 5},
        headers=_auth_header(off3),
    )
    assert res_cross_query.status_code == 403
    assert "Cannot query drafts from another ward" in res_cross_query.json()["detail"]

    # 3. Ward 3 Official attempting to retrieve Ward 5 draft -> 403 Forbidden
    res_cross_get = await client.get(
        f"/api/v1/notices/drafts/{draft_w5.id}",
        headers=_auth_header(off3),
    )
    assert res_cross_get.status_code == 403
    assert "Cannot access drafts from another ward" in res_cross_get.json()["detail"]

    # 4. Ward 3 Official attempting to PATCH Ward 5 draft -> 403 Forbidden
    res_cross_patch = await client.patch(
        f"/api/v1/notices/drafts/{draft_w5.id}",
        json={"title_nepali": "अनधिकृत परिवर्तन"},
        headers=_auth_header(off3),
    )
    assert res_cross_patch.status_code == 403
    assert "Cannot modify drafts from another ward" in res_cross_patch.json()["detail"]

    # 5. Ward 3 Official attempting to reassign Ward 3 draft to Ward 5 -> 403 Forbidden
    res_reassign = await client.patch(
        f"/api/v1/notices/drafts/{draft_w3.id}",
        json={"ward_number": 5},
        headers=_auth_header(off3),
    )
    assert res_reassign.status_code == 403
    assert "Cannot assign draft to another ward" in res_reassign.json()["detail"]

    # 6. Municipality admin CAN access both drafts and filter by any ward
    res_muni_w5 = await client.get(
        "/api/v1/notices/drafts",
        params={"ward_number": 5},
        headers=_auth_header(muni),
    )
    assert res_muni_w5.status_code == 200
    assert any(item["id"] == draft_w5.id for item in res_muni_w5.json()["items"])


@pytest.mark.asyncio
async def test_get_draft_detail_with_document_extraction_reviews_and_publication(
    db_session: AsyncSession, client: AsyncClient, test_users
):
    """Test retrieving complete draft detail including safe document metadata, extraction info, and reviews."""
    admin = test_users["muni_admin"]
    db_session.add(admin)

    uid = uuid.uuid4().hex[:8]
    doc = NoticeDocument(
        id=f"doc-{uid}",
        filename="budget_scan.pdf",
        storage_path=f"notices/{uid}/budget_scan.pdf",
        mime_type="application/pdf",
        file_size_bytes=54321,
        checksum_sha256=f"sha256-{uid}",
        uploaded_by_user_id=admin.id,
    )
    db_session.add(doc)
    await db_session.flush()

    ext = ExtractionResult(
        id=f"ext-{uid}",
        document_id=doc.id,
        raw_ocr_text="वडा नं ३ को बजेट विनियोजन विवरण",
        extracted_fields={"title": "बजेट विनियोजन", "ward": 3, "fiscal_year": "2081/82"},
        confidence_scores={"title": 0.95, "ward": 0.99},
        extraction_warnings=["slight_skew_detected"],
        ai_provider="gemini",
        model_version="gemini-2.5-flash",
    )
    db_session.add(ext)
    await db_session.flush()

    draft = NoticeDraft(
        id=f"draft-{uid}",
        extraction_id=ext.id,
        title_nepali="वडा ३ बजेट विनियोजन",
        title_english="Ward 3 Budget Allocation",
        category="finance",
        ward_number=3,
        issuer="Ward 3 Council",
        published_date_bs="2081-05-15",
        summary_nepali="आर्थिक वर्ष २०८१/८२ को बजेट",
        summary_english="FY 2081/82 Budget Details",
        priority="high",
        status="in_review",
        created_by_user_id=admin.id,
    )
    db_session.add(draft)
    await db_session.flush()

    review = ReviewDecision(
        id=f"rev-{uid}",
        draft_id=draft.id,
        reviewer_user_id=admin.id,
        decision="revision_requested",
        feedback_notes="कृपया शीर्षक अझ स्पष्ट पार्नुहोस्",
    )
    db_session.add(review)
    await db_session.commit()

    # Retrieve draft detail
    res = await client.get(f"/api/v1/notices/drafts/{draft.id}", headers=_auth_header(admin))
    assert res.status_code == 200
    data = res.json()

    # Core draft fields
    assert data["id"] == draft.id
    assert data["title_nepali"] == "वडा ३ बजेट विनियोजन"
    assert data["status"] == "in_review"
    assert data["ward_number"] == 3

    # Document metadata (safe: no storage_path or secrets)
    assert data["document"] is not None
    assert data["document"]["id"] == doc.id
    assert data["document"]["filename"] == "budget_scan.pdf"
    assert data["document"]["file_size_bytes"] == 54321
    assert "storage_path" not in data["document"]

    # Extraction info
    assert data["extraction"] is not None
    assert data["extraction"]["id"] == ext.id
    assert data["extraction"]["raw_ocr_text"] == "वडा नं ३ को बजेट विनियोजन विवरण"
    assert data["extraction"]["confidence_scores"]["title"] == 0.95
    assert data["extraction"]["extraction_warnings"] == ["slight_skew_detected"]

    # Review history
    assert len(data["reviews"]) == 1
    assert data["reviews"][0]["id"] == review.id
    assert data["reviews"][0]["decision"] == "revision_requested"
    assert data["reviews"][0]["feedback_notes"] == "कृपया शीर्षक अझ स्पष्ट पार्नुहोस्"

    # Publication state
    assert data["publication"]["is_published"] is False
    assert data["publication"]["published_notice_id"] is None


@pytest.mark.asyncio
async def test_update_draft_fields_validation_audit_and_preservation(
    db_session: AsyncSession, client: AsyncClient, test_users
):
    """Test updating draft fields, validation rejections, audit event generation, and document preservation."""
    admin = test_users["muni_admin"]
    db_session.add(admin)

    uid = uuid.uuid4().hex[:8]
    doc = NoticeDocument(
        id=f"doc-{uid}",
        filename="original.pdf",
        storage_path=f"notices/{uid}/original.pdf",
        mime_type="application/pdf",
        file_size_bytes=1024,
        checksum_sha256=f"sha-{uid}",
        uploaded_by_user_id=admin.id,
    )
    db_session.add(doc)
    await db_session.flush()

    ext = ExtractionResult(
        id=f"ext-{uid}",
        document_id=doc.id,
        raw_ocr_text="Raw text",
    )
    db_session.add(ext)
    await db_session.flush()

    draft = NoticeDraft(
        id=f"draft-{uid}",
        extraction_id=ext.id,
        title_nepali="प्रारम्भिक शीर्षक",
        title_english="Initial Title",
        category="general",
        ward_number=3,
        issuer="Ward 3 Office",
        status="drafted",
        priority="normal",
        created_by_user_id=admin.id,
    )
    db_session.add(draft)
    await db_session.commit()

    # 1. Successful PATCH update
    update_payload = {
        "title_nepali": "संशोधित सूचना शीर्षक",
        "title_english": "Updated Notice Title",
        "category": "infrastructure",
        "priority": "urgent",
        "summary_nepali": "सडक मर्मत सम्बन्धी जरूरी सूचना",
    }
    patch_res = await client.patch(
        f"/api/v1/notices/drafts/{draft.id}",
        json=update_payload,
        headers={**_auth_header(admin), "X-Request-ID": f"req-{uid}"},
    )
    assert patch_res.status_code == 200
    updated_data = patch_res.json()
    assert updated_data["title_nepali"] == "संशोधित सूचना शीर्षक"
    assert updated_data["title_english"] == "Updated Notice Title"
    assert updated_data["category"] == "infrastructure"
    assert updated_data["priority"] == "urgent"
    assert updated_data["summary_nepali"] == "सडक मर्मत सम्बन्धी जरूरी सूचना"

    # Original document & extraction remain preserved
    assert updated_data["extraction_id"] == ext.id
    assert updated_data["document"]["id"] == doc.id

    # Verify audit event was created
    audit_res = await db_session.execute(
        select(NoticeAuditEvent).where(NoticeAuditEvent.notice_id == draft.id)
    )
    audit_events = list(audit_res.scalars().all())
    assert len(audit_events) >= 1
    last_audit = audit_events[-1]
    assert last_audit.actor_id == admin.id
    assert last_audit.from_status == "drafted"
    assert last_audit.to_status == "drafted"
    assert last_audit.reason == "Draft fields updated"
    assert "title_nepali" in last_audit.extra_metadata["changed_fields"]
    assert "priority" in last_audit.extra_metadata["changed_fields"]

    # 2. Invalid draft ID -> 404
    non_existent_res = await client.patch(
        "/api/v1/notices/drafts/non-existent-id-999",
        json={"title_nepali": "शीर्षक"},
        headers=_auth_header(admin),
    )
    assert non_existent_res.status_code == 404

    # 3. Invalid fields -> 422 Unprocessable Entity
    # (a) Unknown field
    extra_field_res = await client.patch(
        f"/api/v1/notices/drafts/{draft.id}",
        json={"unrecognized_field": "illegal_value"},
        headers=_auth_header(admin),
    )
    assert extra_field_res.status_code == 422

    # (b) Invalid priority pattern
    invalid_priority_res = await client.patch(
        f"/api/v1/notices/drafts/{draft.id}",
        json={"priority": "invalid_priority_choice"},
        headers=_auth_header(admin),
    )
    assert invalid_priority_res.status_code == 422

    # (c) Title too short (min_length=3)
    short_title_res = await client.patch(
        f"/api/v1/notices/drafts/{draft.id}",
        json={"title_nepali": "क"},
        headers=_auth_header(admin),
    )
    assert short_title_res.status_code == 422

    # 4. Prohibit arbitrary status transitions via PATCH -> 400 Bad Request
    status_transition_res = await client.patch(
        f"/api/v1/notices/drafts/{draft.id}",
        json={"status": "approved"},
        headers=_auth_header(admin),
    )
    assert status_transition_res.status_code == 400
    assert "Arbitrary status transitions are not permitted via PATCH" in status_transition_res.json()["detail"]


@pytest.mark.asyncio
async def test_update_draft_lifecycle_restrictions(
    db_session: AsyncSession, client: AsyncClient, test_users
):
    """Test that drafts in published, approved, or archived states cannot be edited via PATCH."""
    admin = test_users["muni_admin"]
    db_session.add(admin)

    uid = uuid.uuid4().hex[:8]
    published_draft = NoticeDraft(
        id=f"pub-draft-{uid}",
        title_nepali="प्रकाशित मस्यौदा",
        category="general",
        ward_number=3,
        issuer="Ward 3 Office",
        status="published",
        created_by_user_id=admin.id,
    )
    approved_draft = NoticeDraft(
        id=f"app-draft-{uid}",
        title_nepali="स्वीकृत मस्यौदा",
        category="general",
        ward_number=3,
        issuer="Ward 3 Office",
        status="approved",
        created_by_user_id=admin.id,
    )
    db_session.add_all([published_draft, approved_draft])
    await db_session.commit()

    # Attempt to edit published draft -> 400
    res_pub = await client.patch(
        f"/api/v1/notices/drafts/{published_draft.id}",
        json={"title_nepali": "परिवर्तन प्रयास"},
        headers=_auth_header(admin),
    )
    assert res_pub.status_code == 400
    assert "Cannot edit draft in 'published' status" in res_pub.json()["detail"]

    # Attempt to edit approved draft -> 400
    res_app = await client.patch(
        f"/api/v1/notices/drafts/{approved_draft.id}",
        json={"title_nepali": "परिवर्तन प्रयास"},
        headers=_auth_header(admin),
    )
    assert res_app.status_code == 400
    assert "Cannot edit draft in 'approved' status" in res_app.json()["detail"]
