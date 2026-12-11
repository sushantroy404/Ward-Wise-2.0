"""Phase 10 Tests: Hello Sarkar Grievance Preparation, IDOR, Opt-in AI, PII Stripping, and Deletion."""

import io
import uuid
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.exceptions import BadRequestException, ForbiddenException
from backend.app.models.user import User, UserRole
from backend.app.modules.grievances.api import (
    AISuggestRequest,
    GrievanceCreate,
    SubmitMarkRequest,
    ai_suggest_wording,
    create_grievance_draft,
    delete_grievance,
    export_grievance_text,
    get_grievance,
    mark_submitted_by_user,
    register_grievance_storage_policy,
)
from backend.app.services.storage_service import LocalStorageBackend, StorageService

PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


async def _create_user(db: AsyncSession, name: str) -> User:
    u = User(
        id=str(uuid.uuid4()),
        email=f"{name}_{uuid.uuid4().hex[:6]}@example.com",
        username=f"{name}_{uuid.uuid4().hex[:6]}",
        hashed_password="x",
        full_name=f"User {name}",
        role=UserRole.CITIZEN,
        is_active=True,
    )
    db.add(u)
    await db.flush()
    return u


@pytest.mark.asyncio
async def test_hello_sarkar_idor_opt_in_pii_and_lifecycle(tmp_path, db_session: AsyncSession):
    owner = await _create_user(db_session, "hs_owner")
    other = await _create_user(db_session, "hs_other")

    # 1. Create Nepali grievance draft with phone & email
    g = await create_grievance_draft(
        GrievanceCreate(
            title="वडा ४ खानेपानी समस्या",
            description="मेरो फोन 9841234567 वा test@example.com मा सम्पर्क गर्नुहोला।",
            category="water",
            ward_number=4,
        ),
        db=db_session,
        current_user=owner,
    )

    # 2. IDOR: other user cannot access
    with pytest.raises(ForbiddenException):
        await get_grievance(g.id, db=db_session, current_user=other)

    # 3. AI suggest requires explicit opt_in=True
    with pytest.raises(BadRequestException):
        await ai_suggest_wording(g.id, AISuggestRequest(opt_in=False), db=db_session, current_user=owner)

    # 4. AI suggest strips PII by default
    ai_res = await ai_suggest_wording(g.id, AISuggestRequest(opt_in=True), db=db_session, current_user=owner)
    assert "9841234567" not in ai_res["sanitized_input"]
    assert "test@example.com" not in ai_res["sanitized_input"]
    assert ai_res["requires_manual_acceptance"] is True

    # 5. Export & mark submitted
    exp = await export_grievance_text(g.id, db=db_session, current_user=owner)
    assert "वडा ४ खानेपानी समस्या" in exp["document"]
    marked = await mark_submitted_by_user(g.id, SubmitMarkRequest(reference_number="HS-2026-001"), db=db_session, current_user=owner)
    assert marked.reference_number == "HS-2026-001"

    # 6. Owner-only attachment policy
    register_grievance_storage_policy()
    storage = StorageService(db=db_session, backend=LocalStorageBackend(str(tmp_path)))
    obj = await storage.put(io.BytesIO(PNG_BYTES), "proof.png", "image/png", owner_id=owner.id, purpose="grievance_attachment", actor=owner)
    with pytest.raises(ForbiddenException):
        await storage.get_stream(obj.key, actor=other)

    # 7. Delete
    del_res = await delete_grievance(g.id, db=db_session, current_user=owner)
    assert del_res["status"] == "deleted"
