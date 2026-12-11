"""Unit and integration tests for Phase 8: Notice Event Consumers & Feed Presentation.

Owned by Person 2 (Communities & Engagement).
Tests cover:
1. Idempotent re-delivery safety of notice.published & notice.withdrawn.
2. Ward targeting and preference filtering (opt-out suppression).
3. Withdrawal -> notification removal behavior for both publish notices & deadline reminders.
4. Explore feed notice ranking inputs (recency, deadline proximity, priority).
5. Withdrawal / draft removal from Explore and Unified Search.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.modules.explore.service import ExploreService
from app.modules.notifications.event_bus import (
    DomainEvent,
    InMemoryDomainEventBus,
    setup_notification_event_handlers,
)
from app.modules.notifications.models import Base
from app.modules.notifications.repository import NotificationRepository
from app.modules.notifications.service import NotificationService
from app.modules.search.service import SearchService
from app.services.p2_contracts import (
    AuthenticatedUser,
    CanonicalPostDTO,
    NoticeMetadataDTO,
    StubNoticeReadService,
    StubPostService,
    StubUserLookupService,
    UserSearchResultDTO,
)


@pytest.fixture
def db_session() -> Any:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    sm = sessionmaker(bind=engine)
    session = sm()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def mock_user_lookup() -> StubUserLookupService:
    service = StubUserLookupService()
    service.seed(
        [
            UserSearchResultDTO(id="u-ward4-1", name="Sita Ward 4", ward_label="Ward 4"),
            UserSearchResultDTO(id="u-ward4-2", name="Ram Ward 4", ward_label="Ward 4"),
            UserSearchResultDTO(id="u-ward4-optout", name="Gita Optout", ward_label="Ward 4"),
            UserSearchResultDTO(id="u-ward2-1", name="Hari Ward 2", ward_label="Ward 2"),
            UserSearchResultDTO(id="u-follower-1", name="Anil Follower", ward_label="Ward 1"),
        ]
    )
    return service


def test_notice_published_idempotent_redelivery_and_preferences(
    db_session: Session,
    mock_user_lookup: StubUserLookupService,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify notice.published is safe against re-delivery, respects ward targeting & preferences."""
    monkeypatch.setattr(
        "app.modules.notifications.event_bus.get_user_lookup_service",
        lambda: mock_user_lookup,
    )

    notif_service = NotificationService(db_session)
    repo = NotificationRepository(db_session)

    # u-ward4-optout opts out of civic alerts
    repo.upsert_preference("u-ward4-optout", civic_and_event_reminders=False)

    bus = InMemoryDomainEventBus()
    setup_notification_event_handlers(bus, notif_service)

    event_payload = {
        "notice_id": "notice-pub-101",
        "title": "Ward 4 Water Pipe Maintenance",
        "issuer_name": "Ward 4 Office",
        "ward_number": 4,
        "authority_id": "auth-ward-4",
        "status": "published",
        "is_published": True,
    }

    # 1. First event publish
    bus.publish("notice.published", actor_id="auth-ward-4", payload=event_payload)

    sita_notifs = list(repo.list_by_recipient("u-ward4-1"))
    ram_notifs = list(repo.list_by_recipient("u-ward4-2"))
    optout_notifs = list(repo.list_by_recipient("u-ward4-optout"))
    ward2_notifs = list(repo.list_by_recipient("u-ward2-1"))

    assert len(sita_notifs) == 1
    assert sita_notifs[0].target_id == "notice-pub-101"
    assert "Ward 4 Water Pipe Maintenance" in sita_notifs[0].message_middle
    assert len(ram_notifs) == 1
    # Opted-out citizen receives 0
    assert len(optout_notifs) == 0
    # Other ward resident receives 0
    assert len(ward2_notifs) == 0

    # 2. Re-deliver exact same event (idempotency check)
    bus.publish("notice.published", actor_id="auth-ward-4", payload=event_payload)

    sita_notifs_after = list(repo.list_by_recipient("u-ward4-1"))
    assert len(sita_notifs_after) == 1, "Duplicate notice.published event must not create duplicate notification"

    # 3. Mark as read, then re-deliver again
    repo.mark_as_read(sita_notifs[0].id, "u-ward4-1")
    bus.publish("notice.published", actor_id="auth-ward-4", payload=event_payload)

    sita_notifs_read = list(repo.list_by_recipient("u-ward4-1"))
    assert len(sita_notifs_read) == 1
    assert sita_notifs_read[0].is_read is True, "Re-delivery must not overwrite read status or create new unread"


def test_notice_withdrawn_removes_notifications_and_is_idempotent(
    db_session: Session,
    mock_user_lookup: StubUserLookupService,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify notice.withdrawn retracts both publication notice & deadline reminders from all inboxes."""
    monkeypatch.setattr(
        "app.modules.notifications.event_bus.get_user_lookup_service",
        lambda: mock_user_lookup,
    )

    notif_service = NotificationService(db_session)
    repo = NotificationRepository(db_session)
    bus = InMemoryDomainEventBus()
    setup_notification_event_handlers(bus, notif_service)

    notice_id = "notice-withdrawn-202"

    # Publish notice
    bus.publish(
        "notice.published",
        actor_id="auth-ward-4",
        payload={
            "notice_id": notice_id,
            "title": "Town Hall Meeting",
            "issuer_name": "Ward 4 Office",
            "ward_number": 4,
            "status": "published",
            "is_published": True,
        },
    )

    # Publish deadline reminder
    bus.publish(
        "notice.deadline_approaching",
        actor_id="auth-ward-4",
        payload={
            "notice_id": notice_id,
            "title": "Town Hall Meeting",
            "issuer_name": "Ward 4 Office",
            "ward_number": 4,
            "days_remaining": 2,
            "status": "published",
            "is_published": True,
        },
    )

    # Recipient should have 2 notifications (the publication alert + deadline alert)
    sita_notifs = list(repo.list_by_recipient("u-ward4-1"))
    assert len(sita_notifs) == 2

    # Withdraw the notice
    bus.publish(
        "notice.withdrawn",
        actor_id="auth-ward-4",
        payload={
            "notice_id": notice_id,
            "reason": "Event cancelled due to curfew.",
            "status": "withdrawn",
        },
    )

    # Notifications should be completely retracted
    sita_after = list(repo.list_by_recipient("u-ward4-1"))
    assert len(sita_after) == 0, "Withdrawn notice must remove all associated notifications"

    # Re-delivering notice.withdrawn must be safe and idempotent
    bus.publish(
        "notice.withdrawn",
        actor_id="auth-ward-4",
        payload={"notice_id": notice_id, "status": "withdrawn"},
    )
    sita_after2 = list(repo.list_by_recipient("u-ward4-1"))
    assert len(sita_after2) == 0


def test_explore_notice_ranking_inputs_recency_and_deadline_proximity(
    db_session: Session,
) -> None:
    """Verify Explore feed ranks notices using recency, deadline proximity (<=3d urgency boost), and priority."""
    now = datetime.now(timezone.utc)
    post_service = StubPostService()
    notice_read_service = StubNoticeReadService()

    # Notice 1: Imminent deadline (2 days remaining), urgent priority
    p1 = CanonicalPostDTO(
        id="notice-urgent-soon",
        author_id="ward-4",
        author_name="Ward 4 Office",
        author_avatar_url=None,
        community_id=None,
        community_name=None,
        community_slug=None,
        location_label="Ward 4",
        content="Urgent: Property tax discount deadline approaching.",
        category="government_notice",
        created_at=now - timedelta(days=2),
        visibility="public",
    )
    m1 = NoticeMetadataDTO(
        id="notice-urgent-soon",
        reference_number="REF-001",
        title="Tax Discount Cutoff",
        description="Property tax rebate closes in 2 days.",
        issuing_authority="Ward 4 Office",
        priority="urgent",
        expiry_date=(now + timedelta(days=2)).isoformat(),
        status="published",
    )

    # Notice 2: Very recent (1 hour old), but deadline far away (30 days), normal priority
    p2 = CanonicalPostDTO(
        id="notice-recent-distant",
        author_id="ward-4",
        author_name="Ward 4 Office",
        author_avatar_url=None,
        community_id=None,
        community_name=None,
        community_slug=None,
        location_label="Ward 4",
        content="General Notice: Annual sanitation report published.",
        category="government_notice",
        created_at=now - timedelta(hours=1),
        visibility="public",
    )
    m2 = NoticeMetadataDTO(
        id="notice-recent-distant",
        reference_number="REF-002",
        title="Sanitation Report",
        description="Annual sanitation report.",
        issuing_authority="Ward 4 Office",
        priority="normal",
        expiry_date=(now + timedelta(days=30)).isoformat(),
        status="published",
    )

    # Notice 3: Moderate recency (5 days old), deadline in 5 days, important priority
    p3 = CanonicalPostDTO(
        id="notice-important-mid",
        author_id="ward-4",
        author_name="Ward 4 Office",
        author_avatar_url=None,
        community_id=None,
        community_name=None,
        community_slug=None,
        location_label="Ward 4",
        content="Public Hearing on Ward Development.",
        category="government_notice",
        created_at=now - timedelta(days=5),
        visibility="public",
    )
    m3 = NoticeMetadataDTO(
        id="notice-important-mid",
        reference_number="REF-003",
        title="Public Hearing",
        description="Ward development discussion.",
        issuing_authority="Ward 4 Office",
        priority="important",
        expiry_date=(now + timedelta(days=5)).isoformat(),
        status="published",
    )

    # Notice 4: Expired deadline (expired 2 days ago)
    p4 = CanonicalPostDTO(
        id="notice-expired",
        author_id="ward-4",
        author_name="Ward 4 Office",
        author_avatar_url=None,
        community_id=None,
        community_name=None,
        community_slug=None,
        location_label="Ward 4",
        content="Old Voter Registration Drive.",
        category="government_notice",
        created_at=now - timedelta(days=10),
        visibility="public",
    )
    m4 = NoticeMetadataDTO(
        id="notice-expired",
        reference_number="REF-004",
        title="Voter Drive Closed",
        description="Voter drive ended.",
        issuing_authority="Ward 4 Office",
        priority="normal",
        expiry_date=(now - timedelta(days=2)).isoformat(),
        status="published",
    )

    post_service.seed([p1, p2, p3, p4])
    notice_read_service.seed([m1, m2, m3, m4])

    explore_service = ExploreService(
        session=db_session,
        post_service=post_service,
        notice_read_service=notice_read_service,
    )

    feed = explore_service.get_explore_feed(limit=10)
    returned_ids = [n.id for n in feed.government_notices]

    # notice-urgent-soon has deadline in 2 days (+60 pts) and urgent priority (+30 pts)
    # -> Must rank #1 above general recent notice and expired notice
    assert returned_ids[0] == "notice-urgent-soon"
    # notice-expired has penalty (-1000) -> Must rank last
    assert returned_ids[-1] == "notice-expired"


def test_withdraw_removes_notice_from_explore_and_search(
    db_session: Session,
) -> None:
    """Verify withdrawing a notice immediately removes it from Explore and Unified Search."""
    now = datetime.now(timezone.utc)
    post_service = StubPostService()
    notice_read_service = StubNoticeReadService()

    active_post = CanonicalPostDTO(
        id="notice-active-1",
        author_id="ward-4",
        author_name="Ward 4 Office",
        author_avatar_url=None,
        community_id=None,
        community_name=None,
        community_slug=None,
        location_label="Ward 4",
        content="Community health clinic vaccinations open this week.",
        category="government_notice",
        created_at=now,
        visibility="public",
    )
    active_meta = NoticeMetadataDTO(
        id="notice-active-1",
        reference_number="REF-ACT-1",
        title="Vaccination Clinic",
        description="Vaccinations open this week.",
        issuing_authority="Ward 4 Office",
        status="published",
    )

    withdrawn_post = CanonicalPostDTO(
        id="notice-withdrawn-2",
        author_id="ward-4",
        author_name="Ward 4 Office",
        author_avatar_url=None,
        community_id=None,
        community_name=None,
        community_slug=None,
        location_label="Ward 4",
        content="Road closure notice on Main Highway.",
        category="government_notice",
        created_at=now,
        visibility="public",
    )
    withdrawn_meta = NoticeMetadataDTO(
        id="notice-withdrawn-2",
        reference_number="REF-WITH-2",
        title="Road Closure Notice",
        description="Road closure notice.",
        issuing_authority="Ward 4 Office",
        status="withdrawn",  # Marked withdrawn by P3
    )

    draft_post = CanonicalPostDTO(
        id="notice-draft-3",
        author_id="ward-4",
        author_name="Ward 4 Office",
        author_avatar_url=None,
        community_id=None,
        community_name=None,
        community_slug=None,
        location_label="Ward 4",
        content="Draft budget proposal announcement.",
        category="government_notice",
        created_at=now,
        visibility="draft",
    )
    draft_meta = NoticeMetadataDTO(
        id="notice-draft-3",
        reference_number="REF-DFT-3",
        title="Draft Budget",
        description="Draft budget proposal.",
        issuing_authority="Ward 4 Office",
        status="draft",
    )

    post_service.seed([active_post, withdrawn_post, draft_post])
    notice_read_service.seed([active_meta, withdrawn_meta, draft_meta])

    explore_service = ExploreService(
        session=db_session,
        post_service=post_service,
        notice_read_service=notice_read_service,
    )
    search_service = SearchService(
        session=db_session,
        post_service=post_service,
        notice_read_service=notice_read_service,
    )

    # 1. Explore verification
    explore_feed = explore_service.get_explore_feed(limit=10)
    explore_ids = [n.id for n in explore_feed.government_notices]
    assert "notice-active-1" in explore_ids
    assert "notice-withdrawn-2" not in explore_ids, "Withdrawn notice must not appear in Explore"
    assert "notice-draft-3" not in explore_ids, "Draft notice must not appear in Explore"

    # 2. Search verification (search_notices)
    notices_results = search_service.search_notices("notice", limit=10)
    search_ids = [n.id for n in notices_results]
    assert "notice-withdrawn-2" not in search_ids, "Withdrawn notice must not appear in search_notices"
    assert "notice-draft-3" not in search_ids, "Draft notice must not appear in search_notices"

    # 3. Autocomplete suggest verification
    suggestions = search_service.suggest("Road closure", limit=5)
    sugg_ids = [s["id"] for s in suggestions]
    assert "notice-withdrawn-2" not in sugg_ids, "Withdrawn notice must not appear in autocomplete suggestions"
