"""Phase 10 Integration & Privacy Review: Grievance Retention, Policy, and Zero Search Leakage."""

import uuid
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.config import settings
from backend.app.models.user import User, UserRole
from backend.app.modules.grievances.api import GrievanceCreate, create_grievance_draft
from backend.app.modules.search.service import SearchService
from backend.app.services.storage_service import storage_policy_registry
from backend.app.worker import register_core_handlers


@pytest.mark.asyncio
async def test_grievance_integration_and_no_search_leakage(db_session: AsyncSession):
    assert settings.GRIEVANCE_RETENTION_DAYS == 365
    register_core_handlers()
    policy = storage_policy_registry.get("grievance_attachment")
    assert policy.purpose == "grievance_attachment"

    owner = User(
        id=str(uuid.uuid4()),
        email=f"g_{uuid.uuid4().hex[:6]}@example.com",
        username=f"g_{uuid.uuid4().hex[:6]}",
        hashed_password="x",
        full_name="Grievance Owner",
        role=UserRole.CITIZEN,
        is_active=True,
    )
    db_session.add(owner)
    await db_session.flush()

    secret_phrase = "UniquePrivateGrievanceTokenXYZ"
    await create_grievance_draft(
        GrievanceCreate(title=secret_phrase, description="Private grievance details"),
        db=db_session,
        current_user=owner,
    )

    # Global search must never index or return grievance content
    search_res = await SearchService(db_session).search(secret_phrase, viewer=owner)
    assert search_res.total == 0
