"""Phase 9 Tests: RetrievalService Visibility Enforcement and Result Limits."""

import uuid
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.user import User, UserRole
from backend.app.modules.communities.models import Community, CommunityVisibility
from backend.app.modules.search.retrieval import RetrievalService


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
async def test_retrieval_visibility_and_limits(db_session: AsyncSession):
    owner = await _create_user(db_session, "ret_owner")
    outsider = await _create_user(db_session, "ret_outsider")

    priv = Community(
        id=str(uuid.uuid4()),
        name="Secret Ward Club",
        slug=f"secret-{uuid.uuid4().hex[:6]}",
        description="Private group",
        visibility=CommunityVisibility.PRIVATE,
        ward_number=4,
        member_count=1,
        creator_id=owner.id,
    )
    pub1 = Community(
        id=str(uuid.uuid4()),
        name="Public Ward Club 1",
        slug=f"pub1-{uuid.uuid4().hex[:6]}",
        description="Public group 1",
        visibility=CommunityVisibility.PUBLIC,
        ward_number=4,
        member_count=10,
        creator_id=owner.id,
    )
    pub2 = Community(
        id=str(uuid.uuid4()),
        name="Public Ward Club 2",
        slug=f"pub2-{uuid.uuid4().hex[:6]}",
        description="Public group 2",
        visibility=CommunityVisibility.PUBLIC,
        ward_number=4,
        member_count=5,
        creator_id=owner.id,
    )
    db_session.add_all([priv, pub1, pub2])
    await db_session.flush()

    svc = RetrievalService(db_session)

    # Outsider does not see private community
    res = await svc.retrieve("Ward Club", viewer=outsider, limit=5)
    ids = [r.id for r in res]
    assert priv.id not in ids
    assert pub1.id in ids

    # Bounded limit respected
    limited = await svc.retrieve("Ward Club", viewer=outsider, limit=1)
    assert len(limited) == 1
