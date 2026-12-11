"""Phase 10 Tests: Grievance Status Notifications (IDs only, owner-only)."""

import uuid
from contextlib import asynccontextmanager
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.exceptions import ForbiddenException
from backend.app.models.user import User, UserRole
from backend.app.modules.notifications.models import Notification
from backend.app.modules.notifications.service import NotificationEventSubscriber, NotificationService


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
async def test_grievance_notifications_contain_no_text_and_owner_only(db_session: AsyncSession):
    owner = await _create_user(db_session, "gn_owner")
    other = await _create_user(db_session, "gn_other")

    @asynccontextmanager
    async def session_ctx():
        yield db_session

    sub = NotificationEventSubscriber(session_factory=session_ctx)
    await sub.handle_grievance_event(
        "grievance.draft_ready",
        {
            "owner_id": owner.id,
            "grievance_id": "g-123",
            "status": "ready",
            "description": "SECRET GRIEVANCE TEXT THAT MUST NOT BE STORED",
        },
    )

    notifs = (await db_session.execute(select(Notification).where(Notification.recipient_id == owner.id))).scalars().all()
    assert len(notifs) == 1
    assert "SECRET GRIEVANCE TEXT" not in str(notifs[0].payload)
    assert notifs[0].payload["grievance_id"] == "g-123"

    # Non-owner cannot mark owner's notification as read
    svc = NotificationService(db_session)
    with pytest.raises(ForbiddenException):
        await svc.mark_as_read(other.id, notifs[0].id)
