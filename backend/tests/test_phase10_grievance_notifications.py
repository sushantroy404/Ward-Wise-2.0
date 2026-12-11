"""Unit and integration tests for Phase 10: Grievance Status Notifications.

Owned by Person 2 (Communities & Engagement).
Co-owners: Person 3 (Civic Services & Grievances).

Test coverage:
1. Event handlers for:
   - grievance.draft_ready
   - grievance.exported
   - grievance.status_updated / grievance.status_changed
2. STRICT PRIVACY INVARIANTS:
   - Notification payloads NEVER contain raw grievance text, titles, descriptions, or complaint bodies.
   - Notification bodies (messages) contain IDs only, never leaking grievance content.
   - Notifications are visible EXCLUSIVELY to the owner (recipient isolation).
   - Other citizens, administrators, and unauthorized users cannot retrieve the owner's grievance notifications.
3. User preference enforcement:
   - Suppression when civic_and_event_reminders is opted out.
4. Idempotency & Lifecycle:
   - Re-delivery of identical events is safe and de-duplicated.
   - Successive lifecycle status changes (e.g. submitted -> resolved) are tracked cleanly.
"""

from __future__ import annotations

from typing import Any
import uuid

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.modules.notifications.event_bus import (
    DomainEvent,
    InMemoryDomainEventBus,
    setup_notification_event_handlers,
)
from app.modules.notifications.models import Base, NotificationPreference
from app.modules.notifications.repository import NotificationRepository
from app.modules.notifications.service import NotificationService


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
def notification_system(db_session: Session) -> tuple[InMemoryDomainEventBus, NotificationService]:
    bus = InMemoryDomainEventBus()
    service = NotificationService(db_session)
    setup_notification_event_handlers(bus, service)
    return bus, service


# ---------------------------------------------------------------------------
# Test 1: grievance.draft_ready privacy and owner isolation
# ---------------------------------------------------------------------------
def test_grievance_draft_ready_payload_ids_only_and_owner_isolated(
    db_session: Session,
    notification_system: tuple[InMemoryDomainEventBus, NotificationService],
) -> None:
    bus, service = notification_system
    owner_id = "citizen-ram-01"
    other_citizen_id = "citizen-sita-02"
    grievance_id = "gr-draft-1001"
    draft_id = "draft-token-99"

    # Event payload contains highly confidential complaint data
    sensitive_payload = {
        "grievance_id": grievance_id,
        "draft_id": draft_id,
        "owner_id": owner_id,
        "title": "Corruption in Ward 4 Road Tender",
        "description": "Bribe demanded by contractor at Ward 4 office.",
        "complaint_body": "Full witness statement with names and monetary amounts.",
        "whistleblower_notes": "Do not disclose my phone number 9841000000.",
    }

    bus.publish("grievance.draft_ready", actor_id="ai-agent", payload=sensitive_payload)

    # 1. Verify owner receives the notification
    owner_notifs = service.list_notifications(recipient_id=owner_id)
    assert len(owner_notifs["items"]) == 1
    notif = owner_notifs["items"][0]

    # 2. Assert STRICT payload privacy: IDs and safe tokens only!
    assert notif.payload.get("grievance_id") == grievance_id
    assert notif.payload.get("draft_id") == draft_id
    # Absolutely NO grievance text keys present
    assert "title" not in notif.payload
    assert "description" not in notif.payload
    assert "complaint_body" not in notif.payload
    assert "whistleblower_notes" not in notif.payload

    # 3. Assert STRICT message privacy: NO text leakage in message bodies
    full_text = f"{notif.message_prefix} {notif.message_middle} {notif.message_suffix or ''}"
    assert "Corruption" not in full_text
    assert "Bribe" not in full_text
    assert "contractor" not in full_text
    assert "witness" not in full_text
    assert "9841000000" not in full_text
    assert grievance_id in full_text

    # 4. Assert STRICT recipient isolation: invisible to other citizens
    other_notifs = service.list_notifications(recipient_id=other_citizen_id)
    assert len(other_notifs["items"]) == 0


# ---------------------------------------------------------------------------
# Test 2: grievance.exported privacy and owner isolation
# ---------------------------------------------------------------------------
def test_grievance_exported_payload_ids_only_and_owner_isolated(
    db_session: Session,
    notification_system: tuple[InMemoryDomainEventBus, NotificationService],
) -> None:
    bus, service = notification_system
    owner_id = "citizen-gita-03"
    other_citizen_id = "citizen-hari-04"
    grievance_id = "gr-exp-2002"
    export_id = "pdf-docket-77"

    sensitive_payload = {
        "grievance_id": grievance_id,
        "export_id": export_id,
        "owner_id": owner_id,
        "format": "pdf",
        "subject": "Illegal Waste Dumping in Bagmati Corridor",
        "evidence_summary": "15 photos of illegal dumping by factory.",
        "leak_details": "Chemical smell at midnight.",
    }

    bus.publish("grievance.exported", actor_id="export-worker", payload=sensitive_payload)

    # 1. Owner isolation check
    owner_notifs = service.list_notifications(recipient_id=owner_id)
    assert len(owner_notifs["items"]) == 1
    notif = owner_notifs["items"][0]

    # 2. Payload IDs only
    assert notif.payload.get("grievance_id") == grievance_id
    assert notif.payload.get("export_id") == export_id
    assert notif.payload.get("format") == "pdf"
    assert "subject" not in notif.payload
    assert "evidence_summary" not in notif.payload
    assert "leak_details" not in notif.payload

    # 3. Message check
    assert grievance_id in notif.message_middle
    assert "Illegal Waste" not in notif.message_middle
    assert "Chemical smell" not in notif.message_middle

    # 4. Other user cannot see it
    other_notifs = service.list_notifications(recipient_id=other_citizen_id)
    assert len(other_notifs["items"]) == 0


# ---------------------------------------------------------------------------
# Test 3: grievance.status_updated privacy and owner isolation
# ---------------------------------------------------------------------------
def test_grievance_status_updated_payload_ids_only_and_owner_isolated(
    db_session: Session,
    notification_system: tuple[InMemoryDomainEventBus, NotificationService],
) -> None:
    bus, service = notification_system
    owner_id = "citizen-bikash-05"
    eavesdropper_id = "citizen-eavesdropper-99"
    grievance_id = "gr-stat-3003"

    sensitive_payload = {
        "grievance_id": grievance_id,
        "owner_id": owner_id,
        "status": "under_investigation",
        "previous_status": "submitted",
        "internal_case_notes": "Officer dispatched to inspect Ward 3 water supply.",
        "complaint_allegation": "Water valve deliberately shut off.",
    }

    bus.publish("grievance.status_updated", actor_id="ward-official-1", payload=sensitive_payload)

    # 1. Owner check
    owner_notifs = service.list_notifications(recipient_id=owner_id)
    assert len(owner_notifs["items"]) == 1
    notif = owner_notifs["items"][0]

    # 2. Payload check: status and IDs only
    assert notif.payload.get("grievance_id") == grievance_id
    assert notif.payload.get("status") == "under_investigation"
    assert notif.payload.get("previous_status") == "submitted"
    assert "internal_case_notes" not in notif.payload
    assert "complaint_allegation" not in notif.payload

    # 3. Message check
    assert grievance_id in notif.message_middle
    assert "under_investigation" in notif.message_middle
    assert "Water valve" not in notif.message_middle
    assert "Officer dispatched" not in notif.message_middle

    # 4. Eavesdropper sees nothing
    assert len(service.list_notifications(recipient_id=eavesdropper_id)["items"]) == 0


# ---------------------------------------------------------------------------
# Test 4: Notification Preferences Suppression
# ---------------------------------------------------------------------------
def test_grievance_notifications_respect_user_preferences(
    db_session: Session,
    notification_system: tuple[InMemoryDomainEventBus, NotificationService],
) -> None:
    bus, service = notification_system
    repo = NotificationRepository(db_session)
    opted_out_user = "user-opted-out"

    # User explicitly disables civic_and_event_reminders
    pref = NotificationPreference(
        id=str(uuid.uuid4()),
        user_id=opted_out_user,
        civic_and_event_reminders=False,
        pinned_announcements=True,
        replies_and_reactions=True,
    )
    db_session.add(pref)
    db_session.commit()

    # Publish events
    bus.publish(
        "grievance.draft_ready",
        actor_id="ai-agent",
        payload={"grievance_id": "gr-opt-1", "owner_id": opted_out_user},
    )
    bus.publish(
        "grievance.status_updated",
        actor_id="ward-admin",
        payload={"grievance_id": "gr-opt-1", "owner_id": opted_out_user, "status": "resolved"},
    )

    # No notification should be delivered
    notifs = service.list_notifications(recipient_id=opted_out_user)
    assert len(notifs["items"]) == 0


# ---------------------------------------------------------------------------
# Test 5: Idempotent re-delivery safety & Multiple status lifecycle
# ---------------------------------------------------------------------------
def test_grievance_idempotency_and_lifecycle_updates(
    db_session: Session,
    notification_system: tuple[InMemoryDomainEventBus, NotificationService],
) -> None:
    bus, service = notification_system
    owner_id = "citizen-lifecycle-1"
    grievance_id = "gr-life-4004"

    # 1. Draft ready
    bus.publish(
        "grievance.draft_ready",
        actor_id="system",
        payload={"grievance_id": grievance_id, "owner_id": owner_id},
    )
    # Re-delivery of same event
    bus.publish(
        "grievance.draft_ready",
        actor_id="system",
        payload={"grievance_id": grievance_id, "owner_id": owner_id},
    )

    notifs = service.list_notifications(recipient_id=owner_id)
    # Idempotency prevents duplication of draft ready
    assert len(notifs["items"]) == 1

    # 2. Exported
    bus.publish(
        "grievance.exported",
        actor_id="export-worker",
        payload={"grievance_id": grievance_id, "owner_id": owner_id, "export_id": "exp-1"},
    )
    # Re-delivery of export
    bus.publish(
        "grievance.exported",
        actor_id="export-worker",
        payload={"grievance_id": grievance_id, "owner_id": owner_id, "export_id": "exp-1"},
    )

    notifs_2 = service.list_notifications(recipient_id=owner_id)
    # Draft + Export = 2 items
    assert len(notifs_2["items"]) == 2

    # 3. Status updated: submitted -> investigating -> resolved
    bus.publish(
        "grievance.status_updated",
        actor_id="ward-1",
        payload={"grievance_id": grievance_id, "owner_id": owner_id, "status": "investigating"},
    )
    bus.publish(
        "grievance.status_updated",
        actor_id="ward-1",
        payload={"grievance_id": grievance_id, "owner_id": owner_id, "status": "resolved"},
    )

    notifs_3 = service.list_notifications(recipient_id=owner_id)
    # Draft (1) + Export (1) + Status Investigating (1) + Status Resolved (1) = 4 items
    assert len(notifs_3["items"]) == 4


# ---------------------------------------------------------------------------
# Test 6: Safety when owner or grievance_id is missing
# ---------------------------------------------------------------------------
def test_grievance_events_dropped_safely_when_missing_identifiers(
    db_session: Session,
    notification_system: tuple[InMemoryDomainEventBus, NotificationService],
) -> None:
    bus, service = notification_system

    # Missing owner_id
    bus.publish(
        "grievance.draft_ready",
        actor_id="system",
        payload={"grievance_id": "gr-no-owner"},
    )

    # Missing grievance_id
    bus.publish(
        "grievance.status_updated",
        actor_id="system",
        payload={"owner_id": "citizen-1", "status": "resolved"},
    )

    # Nothing created
    assert len(service.list_notifications(recipient_id="citizen-1")["items"]) == 0
