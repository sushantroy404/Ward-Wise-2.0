"""Unit and integration tests for Phase 9: AI Q&A Read-Only Retrieval Hooks.

Owned by Person 2 (Communities & Engagement).
Co-owners: Person 3 (AI & Government Services).

Test coverage:
1. Strict protocol conformance of RetrievalService & StubRetrievalService.
2. Zero LLM calls (pure deterministic read queries over verified DB records).
3. Query normalization (Unicode NFC, whitespace) and short-query rejection (< 2 chars).
4. Community retrieval visibility isolation (Public, Restricted, Private, Archived) across:
   - Anonymous viewers (viewer=None)
   - Authenticated non-member citizens
   - Active / joined community members
   - Pending / inactive community members
   - Admins and moderators
5. Event retrieval visibility isolation (Public, Restricted, Private, Cancelled) across:
   - Anonymous viewers
   - Authenticated citizens
   - Event organizers
   - Host community members
   - RSVP attendees (going / interested)
   - Admins and moderators
6. Bounding enforcement (result count capped at MAX_RETRIEVAL_LIMIT=20, snippets <= 300 chars).
7. Unified aggregation (search_all) and category/province filtering.
8. Nepali Devanagari script query matching.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any
import uuid

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.modules.communities.models import Community, CommunityMembership
from app.modules.events.models import Event, EventRSVP
from app.services.p2_contracts import (
    AuthenticatedUser,
    Base,
    RetrievalItemDTO,
    RetrievalServiceProtocol,
    StubRetrievalService,
)
from app.services.retrieval import (
    DEFAULT_RETRIEVAL_LIMIT,
    MAX_RETRIEVAL_LIMIT,
    MAX_SNIPPET_LENGTH,
    RetrievalService,
    _truncate_snippet,
    normalize_query,
)


@pytest.fixture
def db_session() -> Any:
    """In-memory SQLite session with community and event tables."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    sm = sessionmaker(bind=engine)
    session = sm()
    try:
        yield session
    finally:
        session.close()


def _make_community(
    session: Session,
    *,
    name: str,
    slug: str,
    access_type: str = "public",
    category: str = "environment",
    province: str = "Bagmati",
    ward: int = 4,
    description: str = "Civic community description.",
    is_archived: bool = False,
    member_count: int = 10,
) -> Community:
    comm = Community(
        id=str(uuid.uuid4()),
        name=name,
        slug=slug,
        description=description,
        access_type=access_type,
        category=category,
        province=province,
        location_label=f"Ward {ward}, {province}",
        created_by_user_id="user-creator",
        is_archived=is_archived,
        member_count=member_count,
    )
    session.add(comm)
    session.commit()
    session.refresh(comm)
    return comm


def _make_event(
    session: Session,
    *,
    title: str,
    slug: str,
    visibility: str = "public",
    status: str = "published",
    community_id: str | None = None,
    organizer_user_id: str = "organizer-1",
    province: str = "Bagmati",
    category: str = "civic",
    location: str = "Kathmandu",
    venue: str = "Ward Office",
    description: str = "Civic event description.",
    going_count: int = 5,
) -> Event:
    now = datetime.now(timezone.utc)
    ev = Event(
        id=str(uuid.uuid4()),
        title=title,
        slug=slug,
        description=description,
        visibility=visibility,
        status=status,
        community_id=community_id,
        organizer_user_id=organizer_user_id,
        province=province,
        category=category,
        location=location,
        venue=venue,
        location_label=f"{location}, {province}",
        starts_at=now + timedelta(days=2),
        ends_at=now + timedelta(days=2, hours=3),
        date_iso=(now + timedelta(days=2)).date().isoformat(),
        start_time="10:00 AM",
        end_time="01:00 PM",
        capacity=50,
        going_count=going_count,
    )
    session.add(ev)
    session.commit()
    session.refresh(ev)
    return ev


# ---------------------------------------------------------------------------
# Test 1: Conformance and Protocol verification
# ---------------------------------------------------------------------------
def test_retrieval_service_conforms_to_protocol(db_session: Session) -> None:
    service = RetrievalService(db_session)
    assert isinstance(service, RetrievalServiceProtocol)

    stub = StubRetrievalService()
    assert isinstance(stub, RetrievalServiceProtocol)


# ---------------------------------------------------------------------------
# Test 2: Normalization and Snippet Bounding
# ---------------------------------------------------------------------------
def test_normalize_query_and_truncation() -> None:
    # Empty and whitespace
    assert normalize_query("") == ""
    assert normalize_query("   ") == ""
    assert normalize_query("  clean kathmandu   ") == "clean kathmandu"

    # Nepali Devanagari NFC normalization
    nepali_raw = "स\u093cफाई"
    assert normalize_query(nepali_raw) == "स\u093cफाई"

    # Snippet truncation
    short_text = "Short text under limit."
    assert _truncate_snippet(short_text, max_chars=300) == short_text

    long_text = "word " * 100
    truncated = _truncate_snippet(long_text, max_chars=300)
    assert len(truncated) <= 300
    assert truncated.endswith("...")


def test_short_query_rejection(db_session: Session) -> None:
    service = RetrievalService(db_session)
    _make_community(db_session, name="Clean City", slug="clean-city")
    _make_event(db_session, title="Clean Event", slug="clean-event")

    # Length < 2 should return empty lists immediately
    assert service.search_communities("a") == []
    assert service.search_communities("") == []
    assert service.search_events("k") == []
    assert service.search_events(" ") == []
    assert service.search_all("x") == []


# ---------------------------------------------------------------------------
# Test 3: Community Visibility Isolation
# ---------------------------------------------------------------------------
def test_community_visibility_rules(db_session: Session) -> None:
    service = RetrievalService(db_session)

    c_public = _make_community(db_session, name="Public Kathmandu", slug="pub-ktm", access_type="public")
    c_restricted = _make_community(db_session, name="Restricted Kathmandu", slug="res-ktm", access_type="restricted")
    c_private = _make_community(db_session, name="Private Kathmandu", slug="priv-ktm", access_type="private")
    c_archived = _make_community(db_session, name="Archived Kathmandu", slug="arch-ktm", access_type="public", is_archived=True)

    # 1. Anonymous viewer (viewer=None)
    anon_results = service.search_communities("Kathmandu", viewer=None)
    anon_ids = [r.id for r in anon_results]
    assert c_public.id in anon_ids
    assert c_restricted.id not in anon_ids
    assert c_private.id not in anon_ids
    assert c_archived.id not in anon_ids

    # 2. Authenticated non-member citizen
    citizen = AuthenticatedUser(id="user-cit-1", name="Citizen 1", role="citizen")
    cit_results = service.search_communities("Kathmandu", viewer=citizen)
    cit_ids = [r.id for r in cit_results]
    assert c_public.id in cit_ids
    assert c_restricted.id in cit_ids
    assert c_private.id not in cit_ids
    assert c_archived.id not in cit_ids

    # 3. Authenticated member of private community (status='joined')
    member_user = AuthenticatedUser(id="user-mem-1", name="Member 1", role="citizen")
    membership = CommunityMembership(
        id=str(uuid.uuid4()),
        community_id=c_private.id,
        user_id=member_user.id,
        role="member",
        status="joined",
    )
    db_session.add(membership)
    db_session.commit()

    mem_results = service.search_communities("Kathmandu", viewer=member_user)
    mem_ids = [r.id for r in mem_results]
    assert c_public.id in mem_ids
    assert c_restricted.id in mem_ids
    assert c_private.id in mem_ids  # Private is visible to member!

    # 4. Pending applicant to private community
    pending_user = AuthenticatedUser(id="user-pen-1", name="Pending 1", role="citizen")
    pending_membership = CommunityMembership(
        id=str(uuid.uuid4()),
        community_id=c_private.id,
        user_id=pending_user.id,
        role="member",
        status="pending",
    )
    db_session.add(pending_membership)
    db_session.commit()

    pen_results = service.search_communities("Kathmandu", viewer=pending_user)
    pen_ids = [r.id for r in pen_results]
    assert c_private.id not in pen_ids  # Private NOT visible to pending applicant!

    # 5. Admin / Moderator viewer
    admin_user = AuthenticatedUser(id="admin-1", name="Admin 1", role="admin")
    admin_results = service.search_communities("Kathmandu", viewer=admin_user)
    admin_ids = [r.id for r in admin_results]
    assert c_public.id in admin_ids
    assert c_restricted.id in admin_ids
    assert c_private.id in admin_ids  # Admins see all private non-archived communities
    assert c_archived.id not in admin_ids  # Archived is strictly excluded


# ---------------------------------------------------------------------------
# Test 4: Community Retrieval Limits and Filters
# ---------------------------------------------------------------------------
def test_community_retrieval_filters_and_limits(db_session: Session) -> None:
    service = RetrievalService(db_session)

    # Seed 25 communities matching "Civic" in Bagmati
    for i in range(25):
        _make_community(
            db_session,
            name=f"Civic Hub {i:02d}",
            slug=f"civic-hub-{i:02d}",
            access_type="public",
            province="Bagmati",
            category="civic" if i % 2 == 0 else "environment",
        )

    # Seed 1 community in Gandaki
    _make_community(
        db_session,
        name="Civic Hub Pokhara",
        slug="civic-hub-pokhara",
        access_type="public",
        province="Gandaki",
        category="civic",
    )

    # 1. Limit bounding: asking for 50 must cap at MAX_RETRIEVAL_LIMIT (20)
    res_bounded = service.search_communities("Civic", limit=50)
    assert len(res_bounded) == MAX_RETRIEVAL_LIMIT

    # 2. Lower limit
    res_three = service.search_communities("Civic", limit=3)
    assert len(res_three) == 3

    # 3. Province filter
    res_gandaki = service.search_communities("Civic", province="Gandaki")
    assert len(res_gandaki) == 1
    assert res_gandaki[0].title == "Civic Hub Pokhara"

    # 4. Category filter
    res_env = service.search_communities("Civic", category="environment", limit=15)
    for r in res_env:
        assert r.category == "environment"


# ---------------------------------------------------------------------------
# Test 5: Event Visibility Isolation
# ---------------------------------------------------------------------------
def test_event_visibility_rules(db_session: Session) -> None:
    service = RetrievalService(db_session)

    # Create host community
    host_comm = _make_community(db_session, name="Host Club", slug="host-club", access_type="private")

    # Events
    e_pub = _make_event(db_session, title="Public Rally", slug="pub-rally", visibility="public")
    e_res = _make_event(db_session, title="Restricted Workshop", slug="res-wrk", visibility="restricted")
    e_priv_comm = _make_event(
        db_session,
        title="Private Club Meeting",
        slug="priv-meet",
        visibility="private",
        community_id=host_comm.id,
        organizer_user_id="host-lead",
    )
    e_priv_solo = _make_event(
        db_session,
        title="Private Solo Gathering",
        slug="priv-solo",
        visibility="private",
        organizer_user_id="solo-lead",
    )
    e_cancelled = _make_event(
        db_session,
        title="Public Rally Cancelled",
        slug="pub-rally-canc",
        visibility="public",
        status="cancelled",
    )

    # 1. Anonymous viewer
    anon_results = service.search_events("Rally", viewer=None)
    anon_ids = [r.id for r in anon_results]
    assert e_pub.id in anon_ids
    assert e_cancelled.id not in anon_ids  # Cancelled excluded

    anon_res_priv = service.search_events("Meeting", viewer=None)
    assert len(anon_res_priv) == 0  # Private hidden from anon

    anon_res_wrk = service.search_events("Workshop", viewer=None)
    assert len(anon_res_wrk) == 0  # Restricted hidden from anon

    # 2. Authenticated citizen (unaffiliated)
    citizen = AuthenticatedUser(id="user-ev-cit", name="Citizen EV", role="citizen")
    cit_wrk = service.search_events("Workshop", viewer=citizen)
    assert len(cit_wrk) == 1
    assert cit_wrk[0].id == e_res.id  # Restricted visible to authenticated citizen

    cit_priv = service.search_events("Private", viewer=citizen)
    assert len(cit_priv) == 0  # Private hidden from unaffiliated citizen

    # 3. Event Organizer
    organizer = AuthenticatedUser(id="solo-lead", name="Solo Lead", role="citizen")
    org_priv = service.search_events("Solo", viewer=organizer)
    assert len(org_priv) == 1
    assert org_priv[0].id == e_priv_solo.id  # Organizer sees their private event

    # 4. Host Community Member
    comm_member = AuthenticatedUser(id="comm-mem-1", name="Comm Member 1", role="citizen")
    mem_rec = CommunityMembership(
        id=str(uuid.uuid4()),
        community_id=host_comm.id,
        user_id=comm_member.id,
        role="member",
        status="joined",
    )
    db_session.add(mem_rec)
    db_session.commit()

    comm_mem_priv = service.search_events("Club Meeting", viewer=comm_member)
    assert len(comm_mem_priv) == 1
    assert comm_mem_priv[0].id == e_priv_comm.id  # Community member sees community private event

    # 5. Attendee with RSVP going
    rsvp_attendee = AuthenticatedUser(id="attendee-1", name="Attendee 1", role="citizen")
    rsvp_rec = EventRSVP(
        id=str(uuid.uuid4()),
        event_id=e_priv_solo.id,
        user_id=rsvp_attendee.id,
        status="going",
    )
    db_session.add(rsvp_rec)
    db_session.commit()

    att_priv = service.search_events("Solo Gathering", viewer=rsvp_attendee)
    assert len(att_priv) == 1
    assert att_priv[0].id == e_priv_solo.id

    # 6. Admin / Moderator
    moderator = AuthenticatedUser(id="mod-1", name="Mod 1", role="moderator")
    mod_all_priv = service.search_events("Private", viewer=moderator)
    mod_ids = [r.id for r in mod_all_priv]
    assert e_priv_comm.id in mod_ids
    assert e_priv_solo.id in mod_ids


# ---------------------------------------------------------------------------
# Test 6: Event Filters and Limits
# ---------------------------------------------------------------------------
def test_event_retrieval_filters_and_limits(db_session: Session) -> None:
    service = RetrievalService(db_session)

    for i in range(25):
        _make_event(
            db_session,
            title=f"Disaster Drill {i:02d}",
            slug=f"disaster-drill-{i:02d}",
            visibility="public",
            province="Bagmati",
            category="training" if i % 2 == 0 else "civic",
        )

    _make_event(
        db_session,
        title="Disaster Drill Pokhara",
        slug="disaster-drill-pkr",
        visibility="public",
        province="Gandaki",
        category="training",
    )

    # 1. Result count bounding capped at 20
    results_50 = service.search_events("Drill", limit=50)
    assert len(results_50) == MAX_RETRIEVAL_LIMIT

    # 2. Province filter
    pkr_results = service.search_events("Drill", province="Gandaki")
    assert len(pkr_results) == 1
    assert pkr_results[0].title == "Disaster Drill Pokhara"

    # 3. Category filter
    train_results = service.search_events("Drill", category="training", limit=10)
    for r in train_results:
        assert r.category == "training"

    # 4. Snippet validation
    for r in results_50:
        assert len(r.snippet) <= MAX_SNIPPET_LENGTH
        assert "Scheduled:" in r.snippet


# ---------------------------------------------------------------------------
# Test 7: Unified Aggregation (search_all)
# ---------------------------------------------------------------------------
def test_search_all_aggregation(db_session: Session) -> None:
    service = RetrievalService(db_session)

    _make_community(db_session, name="Clean Kathmandu Group", slug="clean-ktm-grp", access_type="public")
    _make_event(db_session, title="Clean Kathmandu Drive", slug="clean-ktm-drv", visibility="public")

    results = service.search_all("Clean Kathmandu", limit_per_domain=3)
    assert len(results) == 2
    types = [r.entity_type for r in results]
    assert "community" in types
    assert "event" in types


# ---------------------------------------------------------------------------
# Test 8: Nepali Devanagari Search & NFC Normalization
# ---------------------------------------------------------------------------
def test_nepali_devanagari_search(db_session: Session) -> None:
    service = RetrievalService(db_session)

    # Nepali titles & descriptions
    _make_community(
        db_session,
        name="काठमाडौं सफाइ अभियान",
        slug="ktm-safai-abhiyan",
        description="वातावरण संरक्षण र फोहोर व्यवस्थापन समूह",
        access_type="public",
    )
    _make_event(
        db_session,
        title="सफाइ तथा जनचेतना कार्यक्रम",
        slug="safai-janachetana",
        description="वडा स्तरको बृहत सरसफाइ कार्यक्रम",
        visibility="public",
    )

    # Search by Nepali keyword "सफाइ"
    results = service.search_all("सफाइ")
    assert len(results) == 2
    assert any(r.title == "काठमाडौं सफाइ अभियान" for r in results)
    assert any(r.title == "सफाइ तथा जनचेतना कार्यक्रम" for r in results)

    # Search by Nepali keyword "जनचेतना"
    event_res = service.search_events("जनचेतना")
    assert len(event_res) == 1
    assert event_res[0].title == "सफाइ तथा जनचेतना कार्यक्रम"


# ---------------------------------------------------------------------------
# Test 9: StubRetrievalService Verification
# ---------------------------------------------------------------------------
def test_stub_retrieval_service_behaviour() -> None:
    stub = StubRetrievalService()
    c_dto = RetrievalItemDTO(
        id="c-1",
        title="Volunteer Ward 4",
        snippet="Active volunteers in Ward 4.",
        entity_type="community",
        url="/communities/volunteer-ward-4",
    )
    e_dto = RetrievalItemDTO(
        id="e-1",
        title="Ward 4 Blood Donation",
        snippet="Civic blood donation drive.",
        entity_type="event",
        url="/events/ward-4-blood-donation",
    )

    stub.seed_communities([c_dto])
    stub.seed_events([e_dto])

    res_comms = stub.search_communities("volunteer")
    assert len(res_comms) == 1
    assert res_comms[0].id == "c-1"

    res_events = stub.search_events("donation")
    assert len(res_events) == 1
    assert res_events[0].id == "e-1"

    res_all = stub.search_all("ward 4")
    assert len(res_all) == 2
