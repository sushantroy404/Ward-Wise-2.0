"""Tests for Phase 7: Notice Notifications, Explore Integration, and Search Hook.

Owned by Person 2 (Communities & Engagement).
Verifies:
1. Domain event `notice.published` triggers notifications to citizens of target ward/municipality
   or authority followers, strictly respecting user notification preferences.
2. Unpublished draft notices never trigger notifications on publish or deadline approaching.
3. Background job `engagement.notices.deadline_reminder` and event `notice.deadline_approaching`
   process deadline reminders idempotently.
4. Explore feed integrates government notices via canonical `PostService.list_posts_by_source`
   enriched with read-only metadata from Person 3's `NoticeReadService`, with zero draft leakage.
5. Search integrates published notices through the `PostService` search hook only, never searching
   or leaking unpublished drafts.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Generator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.modules.explore.api import (
    get_db_session as get_explore_db,
    router as explore_router,
)
from app.modules.explore.service import ExploreService
from app.modules.notifications.event_bus import (
    DomainEvent,
    InMemoryDomainEventBus,
    setup_notification_event_handlers,
)
from app.modules.notifications.jobs import (
    JOB_NOTICE_DEADLINE_REMINDER,
    handle_notice_deadline_reminder,
    register_notification_jobs,
)
from app.modules.notifications.models import Notification, NotificationPreference
from app.modules.notifications.repository import NotificationRepository
from app.modules.notifications.service import NotificationService
from app.modules.search.api import (
    get_db_session as get_search_db,
    router as search_router,
)
from app.modules.search.service import SearchService
from app.services.p2_contracts import (
    AuthenticatedUser,
    Base,
    CanonicalPostDTO,
    InlineJobQueue,
    JobDTO,
    NoticeMetadataDTO,
    StubNoticeReadService,
    StubPostService,
    StubUserLookupService,
    UserSearchResultDTO,
    get_notice_read_service,
    get_post_service,
    get_user_lookup_service,
)


# ---------------------------------------------------------------------------
# Test Fixtures & Setup
# ---------------------------------------------------------------------------
@pytest.fixture(scope="session")
def engine():
    eng = create_engine("sqlite:///:memory:", echo=False)
    Base.metadata.create_all(eng)
    return eng


@pytest.fixture
def db_session(engine) -> Generator[Session, None, None]:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    session = session_factory()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def event_bus() -> InMemoryDomainEventBus:
    return InMemoryDomainEventBus()


@pytest.fixture
def post_service() -> StubPostService:
    return StubPostService()


@pytest.fixture
def notice_read_service() -> StubNoticeReadService:
    return StubNoticeReadService()


@pytest.fixture
def user_lookup_service() -> StubUserLookupService:
    service = StubUserLookupService()
    service.seed(
        [
            UserSearchResultDTO(id="u-citizen-w4-1", name="Aarav Sharma", ward_label="Ward 4", role="citizen"),
            UserSearchResultDTO(id="u-citizen-w4-2", name="Binod Adhikari", ward_label="Ward 4", role="citizen"),
            UserSearchResultDTO(id="u-citizen-w3-1", name="Chandra Gurung", ward_label="Ward 3", role="citizen"),
            UserSearchResultDTO(id="u-follower-auth-1", name="Deepa Thapa", ward_label="Ward 1", role="citizen"),
        ],
        followers={
            "auth-ward-4": ["u-follower-auth-1"],
        },
    )
    return service


@pytest.fixture
def notif_service(db_session: Session) -> NotificationService:
    return NotificationService(db_session)


# ---------------------------------------------------------------------------
# 1. Tests for `notice.published` Notification Handler
# ---------------------------------------------------------------------------
def test_notice_published_delivers_to_ward_residents_and_followers(
    db_session: Session,
    event_bus: InMemoryDomainEventBus,
    notif_service: NotificationService,
    user_lookup_service: StubUserLookupService,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verifies that published notices resolve recipients by ward and followers,

    respecting user notification preferences.
    """
    monkeypatch.setattr("app.modules.notifications.event_bus.get_user_lookup_service", lambda: user_lookup_service)
    setup_notification_event_handlers(event_bus, notif_service)

    repo = NotificationRepository(db_session)
    # Configure user preferences:
    # u-citizen-w4-2 opts out of civic and event reminders
    repo.upsert_preference("u-citizen-w4-2", civic_and_event_reminders=False)
    db_session.commit()

    # Emit notice.published domain event for Ward 4
    event_bus.publish(
        event_name="notice.published",
        actor_id="auth-ward-4",
        payload={
            "notice_id": "notice-water-maintenance-2026",
            "title": "Ward 4 Water Pipeline Maintenance Schedule",
            "issuer_name": "Ward 4 Administration",
            "ward_number": 4,
            "authority_id": "auth-ward-4",
            "status": "published",
            "is_published": True,
        },
    )

    # 1. u-citizen-w4-1 (Ward 4 resident, opted in by default) should receive notification
    notifs_w4_1 = repo.list_by_recipient("u-citizen-w4-1", limit=10)
    assert len(notifs_w4_1) == 1
    assert notifs_w4_1[0].type == "civic"
    assert notifs_w4_1[0].target_id == "notice-water-maintenance-2026"
    assert "Ward 4 Water Pipeline Maintenance Schedule" in notifs_w4_1[0].message_middle

    # 2. u-follower-auth-1 (Authority follower) should receive notification
    notifs_follower = repo.list_by_recipient("u-follower-auth-1", limit=10)
    assert len(notifs_follower) == 1
    assert notifs_follower[0].target_id == "notice-water-maintenance-2026"

    # 3. u-citizen-w4-2 (Ward 4 resident, but disabled civic reminders) should NOT receive notification
    notifs_w4_2 = repo.list_by_recipient("u-citizen-w4-2", limit=10)
    assert len(notifs_w4_2) == 0

    # 4. u-citizen-w3-1 (Ward 3 resident, not following auth) should NOT receive notification
    notifs_w3 = repo.list_by_recipient("u-citizen-w3-1", limit=10)
    assert len(notifs_w3) == 0
    assert len(notifs_w3) == 0


def test_notice_published_never_triggers_for_draft_notices(
    db_session: Session,
    event_bus: InMemoryDomainEventBus,
    notif_service: NotificationService,
    user_lookup_service: StubUserLookupService,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Rigorous assertion: draft notices must NEVER leak or trigger notifications."""
    monkeypatch.setattr("app.modules.notifications.event_bus.get_user_lookup_service", lambda: user_lookup_service)
    setup_notification_event_handlers(event_bus, notif_service)

    repo = NotificationRepository(db_session)

    # Emit draft notice with status='draft'
    event_bus.publish(
        event_name="notice.published",
        actor_id="auth-ward-4",
        payload={
            "notice_id": "draft-notice-top-secret",
            "title": "Unpublished Internal Municipal Budget Draft",
            "issuer_name": "Ward 4 Administration",
            "ward_number": 4,
            "status": "draft",
            "is_published": False,
        },
    )

    # Neither resident should receive anything
    notifs_1 = repo.list_by_recipient("u-citizen-w4-1", limit=10)
    notifs_2 = repo.list_by_recipient("u-citizen-w4-2", limit=10)
    assert len(notifs_1) == 0
    assert len(notifs_2) == 0


# ---------------------------------------------------------------------------
# 2. Tests for `notice.deadline_approaching` Event & Job Reminder
# ---------------------------------------------------------------------------
def test_notice_deadline_approaching_event_and_job_idempotency(
    db_session: Session,
    notif_service: NotificationService,
    notice_read_service: StubNoticeReadService,
    user_lookup_service: StubUserLookupService,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verifies deadline approaching notifications with deduplication and idempotency."""
    monkeypatch.setattr("app.modules.notifications.jobs.get_notice_read_service", lambda: notice_read_service)
    monkeypatch.setattr("app.modules.notifications.jobs.get_user_lookup_service", lambda: user_lookup_service)

    notice_read_service.seed([
        NoticeMetadataDTO(
            id="notice-property-tax-2026",
            reference_number="TAX-W4-2026-001",
            title="Ward 4 Annual Property Tax Rebate Deadline",
            description="Citizens eligible for 10% rebate must submit by end of month.",
            issuing_authority="Ward 4 Revenue Department",
            ward_number=4,
            status="published",
            expiry_date="2026-12-31",
        )
    ])

    job_queue = InlineJobQueue()
    register_notification_jobs(job_queue, lambda: db_session)

    # Dispatch deadline reminder job for 3 days remaining
    job = JobDTO(
        id="job-deadline-1",
        name=JOB_NOTICE_DEADLINE_REMINDER,
        payload={
            "notice_id": "notice-property-tax-2026",
            "days_remaining": 3,
            "deadline": "2026-12-31",
            "status": "published",
        },
        idempotency_key="deadline-tax-3d",
        created_at=datetime.now(timezone.utc),
    )

    res1 = handle_notice_deadline_reminder(job, db_session, notice_read_service)
    assert res1["status"] == "completed"
    assert res1["delivered_count"] >= 1

    repo = NotificationRepository(db_session)
    notifs = repo.list_by_recipient("u-citizen-w4-1", limit=10)
    assert len(notifs) == 1
    assert notifs[0].message_prefix == "Deadline Approaching:"
    assert "3 day(s) remaining" in notifs[0].message_middle

    # Re-running the job (duplicate delivery) must be idempotent: delivered_count == 0
    res2 = handle_notice_deadline_reminder(job, db_session, notice_read_service)
    assert res2["status"] == "completed"
    assert res2["delivered_count"] == 0
    assert res2["skipped_count"] >= 1

    # Verify no second notification was added
    notifs_after = repo.list_by_recipient("u-citizen-w4-1", limit=10)
    assert len(notifs_after) == 1


def test_notice_deadline_reminder_skips_unpublished_drafts(
    db_session: Session,
    notice_read_service: StubNoticeReadService,
    user_lookup_service: StubUserLookupService,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verifies deadline reminder explicitly skips draft notices."""
    notice_read_service.seed([
        NoticeMetadataDTO(
            id="draft-notice-confidential",
            reference_number="CONF-2026-09",
            title="Draft Notice Still Under Legal Review",
            description="Not for public release.",
            issuing_authority="Legal Division",
            ward_number=4,
            status="draft",
        )
    ])

    job = JobDTO(
        id="job-draft-deadline",
        name=JOB_NOTICE_DEADLINE_REMINDER,
        payload={
            "notice_id": "draft-notice-confidential",
            "days_remaining": 1,
            "status": "draft",
        },
    )

    res = handle_notice_deadline_reminder(job, db_session, notice_read_service)
    assert res["status"] == "skipped"
    assert "not_published" in res["reason"]

    repo = NotificationRepository(db_session)
    notifs = repo.list_by_recipient("u-citizen-w4-1", limit=10)
    assert len(notifs) == 0


# ---------------------------------------------------------------------------
# 3. Tests for Explore Section: Government Notices & Metadata Enrichment
# ---------------------------------------------------------------------------
def test_explore_section_government_notices_enrichment_and_draft_protection(
    db_session: Session,
    post_service: StubPostService,
    notice_read_service: StubNoticeReadService,
) -> None:
    """Verifies that Explore section displays published notices with P3 metadata

    and strictly filters out unpublished drafts.
    """
    now = datetime.now(timezone.utc)

    # 1. Seed published government notice post in PostService
    published_post = CanonicalPostDTO(
        id="post-gov-notice-1",
        author_id="auth-ward-4",
        author_name="Ward 4 Office",
        author_avatar_url=None,
        community_id=None,
        community_name=None,
        community_slug=None,
        created_at=now,
        location_label="Ward 4",
        visibility="public",
        content="Notice: Road resurfacing will occur from Dec 15 to Dec 18.",
        category="government_notice",
    )

    # 2. Seed unpublished draft notice in PostService
    draft_post = CanonicalPostDTO(
        id="post-gov-draft-2",
        author_id="auth-ward-4",
        author_name="Ward 4 Office",
        author_avatar_url=None,
        community_id=None,
        community_name=None,
        community_slug=None,
        created_at=now,
        location_label="Ward 4",
        visibility="draft",  # Draft visibility!
        content="Draft: Upcoming property revaluation plans (CONFIDENTIAL).",
        category="government_notice",
    )

    post_service.seed([published_post, draft_post])

    # Seed read-only notice metadata in P3 NoticeReadService
    notice_read_service.seed([
        NoticeMetadataDTO(
            id="post-gov-notice-1",
            reference_number="WW-W4-2026-88",
            title="Ward 4 Road Resurfacing Civic Notice",
            description="Road resurfacing schedule and detours.",
            issuing_authority="Dhulikhel Municipality Ward 4",
            department="Infrastructure & Public Works",
            priority="important",
            category="infrastructure",
            ward_number=4,
            status="published",
            expiry_date="2026-12-18",
        ),
        NoticeMetadataDTO(
            id="post-gov-draft-2",
            reference_number="DRAFT-REVAL-2026",
            title="Confidential Draft Property Revaluation",
            description="Draft",
            issuing_authority="Mayor Office",
            status="draft",
        ),
    ])

    service = ExploreService(
        db_session,
        post_service=post_service,
        notice_read_service=notice_read_service,
    )

    explore_resp = service.get_explore_feed()
    notices = explore_resp.government_notices

    # Assertions:
    # 1. Exactly 1 published notice returned
    assert len(notices) == 1
    n = notices[0]
    assert n.id == "post-gov-notice-1"
    assert n.title == "Ward 4 Road Resurfacing Civic Notice"
    assert n.author_name == "Dhulikhel Municipality Ward 4"
    assert n.reference_number == "WW-W4-2026-88"
    assert n.priority == "important"
    assert n.category == "infrastructure"
    assert n.ward_number == 4
    assert n.department == "Infrastructure & Public Works"

    # 2. Draft notice post-gov-draft-2 MUST NOT leak!
    notice_ids = [item.id for item in notices]
    assert "post-gov-draft-2" not in notice_ids
    assert all("CONFIDENTIAL" not in item.content for item in notices)


# ---------------------------------------------------------------------------
# 4. Tests for Search: Published Notices Hook Only & No Draft Leakage
# ---------------------------------------------------------------------------
def test_search_notices_via_post_service_hook_only(
    db_session: Session,
    post_service: StubPostService,
    user_lookup_service: StubUserLookupService,
) -> None:
    """Verifies that published notices are included via the PostService search hook

    and unpublished drafts never leak to search results or typeahead suggestions.
    """
    now = datetime.now(timezone.utc)

    # Seed published notice and unpublished draft
    post_service.seed([
        CanonicalPostDTO(
            id="notice-published-1",
            author_id="auth-ward-4",
            author_name="Ward 4 Admin",
            author_avatar_url=None,
            community_id=None,
            community_name=None,
            community_slug=None,
            created_at=now,
            location_label="Dhulikhel",
            visibility="public",
            content="Official Notice: Dhulikhel Drinking Water Pipeline Maintenance on Saturday.",
            category="government_notice",
        ),
        CanonicalPostDTO(
            id="notice-draft-2",
            author_id="auth-ward-4",
            author_name="Ward 4 Admin",
            author_avatar_url=None,
            community_id=None,
            community_name=None,
            community_slug=None,
            created_at=now,
            location_label="Dhulikhel",
            visibility="draft",
            content="Draft Leak: Secret Emergency Lockdown Proposal.",
            category="government_notice",
        ),
    ])

    service = SearchService(
        db_session,
        post_service=post_service,
        user_lookup=user_lookup_service,
    )

    # 1. Search for 'Pipeline' -> matches published notice
    results = service.search_notices("Pipeline")
    assert len(results) == 1
    assert results[0].id == "notice-published-1"

    # 2. Search for 'Lockdown' (matches unpublished draft content) -> MUST return empty
    draft_results = service.search_notices("Lockdown")
    assert len(draft_results) == 0

    # 3. Unified search_all
    unified = service.search_all("Dhulikhel")
    # Published notice is found in notices and posts
    assert len(unified["notices"]) == 1
    assert unified["notices"][0].id == "notice-published-1"
    # Draft is not in posts
    assert all(p.id != "notice-draft-2" for p in unified["posts"])
    assert all("Lockdown" not in p.content for p in unified["posts"])

    # 4. Suggest endpoint
    suggestions = service.suggest("Drinking")
    notice_suggestions = [s for s in suggestions if s["type"] == "notice"]
    assert len(notice_suggestions) == 1
    assert notice_suggestions[0]["id"] == "notice-published-1"
    assert "/notices/notice-published-1" == notice_suggestions[0]["url"]

    # Draft suggestions test
    draft_suggestions = service.suggest("Secret")
    assert len(draft_suggestions) == 0
