"""Unit and integration tests for Phase 6: Job-based delivery, reminders, and media storage.

Verifies:
1. Duplicate job delivery produces exactly one notification (idempotency key & deduplication).
2. Failures retry up to max_retries before marking job failed.
3. Waitlist promotion processing via background job.
4. Private media access denied for unauthorized viewers, granted for members.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.modules.communities.media import CommunityMediaService, PURPOSE_COMMUNITY_MEDIA
from app.modules.communities.models import Community, CommunityMembership
from app.modules.events.jobs import (
    JOB_EVENT_REMINDER,
    JOB_WAITLIST_PROMOTION,
    handle_event_reminder,
    handle_waitlist_promotion,
    register_event_jobs,
)
from app.modules.events.models import Event, EventRSVP
from app.modules.notifications.channels import (
    EmailNotificationChannel,
    NotificationChannelRegistry,
    PushNotificationChannel,
)
from app.modules.notifications.jobs import (
    JOB_CHANNEL_DISPATCH,
    JOB_NOTIFICATION_DIGEST,
    handle_channel_dispatch,
    handle_notification_digest,
    register_notification_jobs,
)
from app.modules.notifications.models import Notification, NotificationPreference
from app.services.p2_contracts import (
    Base,
    InlineJobQueue,
    JobDTO,
    StubStorageService,
)


@pytest.fixture()
def db_session() -> Session:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session: Session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def job_queue() -> InlineJobQueue:
    return InlineJobQueue()


@pytest.fixture()
def storage_service() -> StubStorageService:
    return StubStorageService()


# =============================================================================
# 1. Idempotency Tests: Duplicate Job Delivery Produces One Notification
# =============================================================================

def test_event_reminder_duplicate_job_produces_one_notification(
    db_session: Session,
    job_queue: InlineJobQueue,
) -> None:
    now = datetime.now(timezone.utc)
    event = Event(
        id="e-remind-1",
        slug="ward-budget-meeting",
        title="Ward Budget Meeting",
        category="civic",
        starts_at=now + timedelta(hours=24),
        ends_at=now + timedelta(hours=26),
        location="Ward Office",
        venue="Conference Room",
        location_label="Ward 4",
        province="Bagmati",
        organizer_user_id="u-ward-chair",
        organizer_name="Chairperson Ram",
        visibility="public",
        status="published",
        capacity=50,
    )
    rsvp1 = EventRSVP(
        id="rsvp-1",
        event_id=event.id,
        user_id="u-citizen-1",
        user_name="Citizen One",
        status="going",
    )
    rsvp2 = EventRSVP(
        id="rsvp-2",
        event_id=event.id,
        user_id="u-citizen-2",
        user_name="Citizen Two",
        status="going",
    )
    db_session.add_all([event, rsvp1, rsvp2])
    db_session.commit()

    register_event_jobs(job_queue, lambda: db_session)

    # Enqueue reminder job with idempotency key
    idempotency_key = f"remind:{event.id}:24h"
    job_id_1 = job_queue.enqueue(
        JOB_EVENT_REMINDER,
        {"event_id": event.id, "window": "24h"},
        idempotency_key=idempotency_key,
    )

    # Process first time
    processed_count = job_queue.process_all()
    assert processed_count == 1

    # Verify notifications created: exactly 1 per attendee
    notifs = list(
        db_session.scalars(
            select(Notification).where(
                Notification.target_type == "event",
                Notification.type == "reminder.due",
            )
        ).all()
    )
    assert len(notifs) == 2
    recipients = {n.recipient_id for n in notifs}
    assert recipients == {"u-citizen-1", "u-citizen-2"}

    # Attempt duplicate job delivery (simulate worker replay / queue redelivery)
    job_id_2 = job_queue.enqueue(
        JOB_EVENT_REMINDER,
        {"event_id": event.id, "window": "24h"},
        idempotency_key=idempotency_key,
    )
    assert job_id_2 == job_id_1  # Queue returns existing job ID

    # Execute direct handler call to test database-level deduplication as well
    job_dup = JobDTO(
        id="job-dup-direct",
        name=JOB_EVENT_REMINDER,
        payload={"event_id": event.id, "window": "24h"},
        idempotency_key=idempotency_key,
    )
    res = handle_event_reminder(job_dup, db_session)
    assert res["reminded_count"] == 0  # Deduplication skipped all

    # Assert notifications table still only has exactly 2 notifications
    notifs_after = list(
        db_session.scalars(
            select(Notification).where(
                Notification.target_type == "event",
                Notification.type == "reminder.due",
            )
        ).all()
    )
    assert len(notifs_after) == 2


def test_digest_notification_duplicate_delivery_produces_one_notification(
    db_session: Session,
    job_queue: InlineJobQueue,
) -> None:
    register_notification_jobs(job_queue, lambda: db_session)

    idempotency_key = "digest:u-citizen-1:daily:2026-10-01"
    payload = {
        "recipient_id": "u-citizen-1",
        "digest_type": "daily",
        "items": [{"title": "Notice 1"}, {"title": "Event 2"}],
    }

    job_id_1 = job_queue.enqueue(
        JOB_NOTIFICATION_DIGEST,
        payload,
        idempotency_key=idempotency_key,
    )
    job_queue.process_all()

    notifs = list(
        db_session.scalars(
            select(Notification).where(
                Notification.recipient_id == "u-citizen-1",
                Notification.type == "notification.digest",
            )
        ).all()
    )
    assert len(notifs) == 1
    assert notifs[0].payload["item_count"] == 2

    # Attempt duplicate enqueue
    job_id_2 = job_queue.enqueue(
        JOB_NOTIFICATION_DIGEST,
        payload,
        idempotency_key=idempotency_key,
    )
    assert job_id_2 == job_id_1

    # Re-run direct handler
    job_dup = JobDTO(id="dup", name=JOB_NOTIFICATION_DIGEST, payload=payload)
    res = handle_notification_digest(job_dup, db_session)
    assert res["status"] == "skipped"

    # Confirm still exactly 1 notification
    count = len(
        list(
            db_session.scalars(
                select(Notification).where(
                    Notification.recipient_id == "u-citizen-1",
                    Notification.type == "notification.digest",
                )
            ).all()
        )
    )
    assert count == 1


# =============================================================================
# 2. Retry Tests: Failures Retry up to max_retries
# =============================================================================

class TransientFailingChannel:
    """Channel that fails a specified number of times before succeeding."""

    name = "transient"

    def __init__(self, fail_times: int = 1) -> None:
        self.fail_times = fail_times
        self.attempts = 0
        self.delivered: list[str] = []

    def send(self, recipient_id: str, title: str, body: str, data: dict[str, Any]) -> bool:
        self.attempts += 1
        if self.attempts <= self.fail_times:
            raise ConnectionError(f"Transient network timeout (attempt {self.attempts})")
        self.delivered.append(recipient_id)
        return True


def test_channel_dispatch_transient_failure_retries_and_succeeds(
    job_queue: InlineJobQueue,
) -> None:
    registry = NotificationChannelRegistry()
    flaky_channel = TransientFailingChannel(fail_times=1)
    registry.register(flaky_channel)

    def _handler(job: JobDTO) -> Any:
        return handle_channel_dispatch(job, registry)

    job_queue.register_handler(JOB_CHANNEL_DISPATCH, _handler)

    job_id = job_queue.enqueue(
        JOB_CHANNEL_DISPATCH,
        {
            "notification_id": "n-1",
            "recipient_id": "u-citizen",
            "channels": ["transient"],
            "title": "Alert",
            "body": "Test body",
        },
        max_retries=2,
    )

    # First attempt: fails and re-queues
    assert job_queue.process_one() is True
    job = job_queue.get_job(job_id)
    assert job is not None
    assert job.status == "queued"
    assert job.retry_count == 1
    assert "Transient network timeout" in (job.error or "")

    # Second attempt: succeeds
    assert job_queue.process_one() is True
    assert job.status == "completed"
    assert job.retry_count == 1
    assert len(flaky_channel.delivered) == 1


def test_channel_dispatch_persistent_failure_exhausts_retries(
    job_queue: InlineJobQueue,
) -> None:
    registry = NotificationChannelRegistry()
    broken_channel = TransientFailingChannel(fail_times=99)
    registry.register(broken_channel)

    def _handler(job: JobDTO) -> Any:
        return handle_channel_dispatch(job, registry)

    job_queue.register_handler(JOB_CHANNEL_DISPATCH, _handler)

    job_id = job_queue.enqueue(
        JOB_CHANNEL_DISPATCH,
        {
            "notification_id": "n-2",
            "recipient_id": "u-citizen",
            "channels": ["transient"],
            "title": "Alert",
            "body": "Test body",
        },
        max_retries=2,
    )

    # Process all cycles until exhausted
    job_queue.process_all()

    job = job_queue.get_job(job_id)
    assert job is not None
    assert job.status == "failed"
    assert job.retry_count == 3  # Initial attempt (0 -> 1) + 2 retries (1 -> 2, 2 -> 3)
    assert "Transient network timeout" in (job.error or "")


# =============================================================================
# 3. Waitlist Promotion Processing Background Job
# =============================================================================

def test_waitlist_promotion_processing_job(
    db_session: Session,
    job_queue: InlineJobQueue,
) -> None:
    now = datetime.now(timezone.utc)
    event = Event(
        id="e-cap-1",
        slug="town-hall-capacity",
        title="Town Hall Capacity",
        category="civic",
        starts_at=now + timedelta(days=2),
        ends_at=now + timedelta(days=2, hours=2),
        location="Hall A",
        location_label="Ward 4",
        province="Bagmati",
        organizer_user_id="u-org",
        visibility="public",
        status="published",
        capacity=1,
        going_count=1,
        waitlist_count=2,
        waitlist_enabled=True,
    )
    # 1 confirmed attendee
    r1 = EventRSVP(id="r1", event_id=event.id, user_id="u-going", status="going")
    # 2 waitlisted attendees
    w1 = EventRSVP(id="w1", event_id=event.id, user_id="u-wait-1", status="waitlist", waitlist_position=1)
    w2 = EventRSVP(id="w2", event_id=event.id, user_id="u-wait-2", status="waitlist", waitlist_position=2)
    db_session.add_all([event, r1, w1, w2])
    db_session.commit()

    register_event_jobs(job_queue, lambda: db_session)

    # Confirmed attendee cancels
    r1.status = "not_going"
    event.going_count = 0
    db_session.add_all([r1, event])
    db_session.commit()

    # Enqueue waitlist promotion job
    job_queue.enqueue(
        JOB_WAITLIST_PROMOTION,
        {"event_id": event.id, "slots": 1},
        idempotency_key=f"promote:{event.id}:slot-1",
    )
    job_queue.process_all()

    # Refresh objects
    db_session.refresh(w1)
    db_session.refresh(w2)
    db_session.refresh(event)

    # First waitlisted user was promoted to "going"
    assert w1.status == "going"
    assert w1.waitlist_position is None
    assert event.going_count == 1

    # Second waitlisted user is now position 1
    assert w2.status == "waitlist"
    assert w2.waitlist_position == 1

    # Promotion notification created for u-wait-1
    notif = db_session.scalar(
        select(Notification).where(
            Notification.recipient_id == "u-wait-1",
            Notification.type == "event.waitlist_promoted",
        )
    )
    assert notif is not None
    assert notif.payload["event_id"] == event.id


# =============================================================================
# 4. Storage & Media Access Policy Tests: Private Media Access Denied
# =============================================================================

def test_private_community_media_access_denied_for_non_members(
    db_session: Session,
    storage_service: StubStorageService,
) -> None:
    # 1. Create a private community
    comm = Community(
        id="c-private-media",
        slug="private-neighborhood-watch",
        name="Private Neighborhood Watch",
        category="safety",
        access_type="private",  # Private community!
        location_label="Ward 4",
        province="Bagmati",
        created_by_user_id="u-owner",
    )
    # Creator is active owner
    m_owner = CommunityMembership(
        id="m-owner",
        community_id=comm.id,
        user_id="u-owner",
        role="owner",
        status="active",
    )
    # Citizen Two is active member
    m_member = CommunityMembership(
        id="m-member",
        community_id=comm.id,
        user_id="u-member",
        role="member",
        status="active",
    )
    db_session.add_all([comm, m_owner, m_member])
    db_session.commit()

    media_service = CommunityMediaService(db_session, storage=storage_service)

    # 2. Upload private cover image
    banner_bytes = b"fake-png-data"
    file_dto = media_service.upload_community_cover(
        community_id=comm.id,
        file_bytes=banner_bytes,
        filename="banner.png",
        content_type="image/png",
        uploader_id="u-owner",
    )

    assert file_dto.is_private is True
    file_key = file_dto.key

    # 3. Check access: Anonymous viewer -> DENIED (returns None)
    anon_url = media_service.resolve_media_url(file_key, viewer_id=None)
    assert anon_url is None

    # 4. Check access: Non-member citizen ("u-outsider") -> DENIED (returns None)
    outsider_url = media_service.resolve_media_url(file_key, viewer_id="u-outsider")
    assert outsider_url is None

    # 5. Check access: Active member ("u-member") -> GRANTED
    member_url = media_service.resolve_media_url(file_key, viewer_id="u-member")
    assert member_url is not None
    assert "https://cdn.wardwise.gov.np/" in member_url

    # 6. Check access: Owner ("u-owner") -> GRANTED
    owner_url = media_service.resolve_media_url(file_key, viewer_id="u-owner")
    assert owner_url is not None


def test_public_community_media_accessible_by_all(
    db_session: Session,
    storage_service: StubStorageService,
) -> None:
    comm = Community(
        id="c-public-media",
        slug="public-cleanup-group",
        name="Public Cleanup Group",
        category="environment",
        access_type="public",
        location_label="Ward 4",
        province="Bagmati",
        created_by_user_id="u-lead",
    )
    db_session.add(comm)
    db_session.commit()

    media_service = CommunityMediaService(db_session, storage=storage_service)

    file_dto = media_service.upload_community_cover(
        community_id=comm.id,
        file_bytes=b"public-data",
        filename="public.jpg",
        content_type="image/jpeg",
        uploader_id="u-lead",
    )

    assert file_dto.is_private is False

    # Anonymous viewer can resolve public media
    assert media_service.resolve_media_url(file_dto.key, viewer_id=None) is not None
    # Any citizen can resolve public media
    assert media_service.resolve_media_url(file_dto.key, viewer_id="u-anyone") is not None
