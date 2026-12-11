"""Domain Event Bus contract and consumer subscription handlers for Notifications.

Owned by Person 2 (Communities & Engagement).
Translates system-wide domain events (from communities, events, civic notices)
into user-facing notifications.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Protocol


@dataclass(slots=True)
class DomainEvent:
    """Canonical representation of an emitted domain event."""

    event_name: str
    actor_id: str
    payload: dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class DomainEventBus(Protocol):
    """Protocol matching Person 1's eventual DomainEventBus infrastructure.

    TODO(contract: domain_events v1): Wire to Person 1's central event bus.
    """

    def subscribe(self, event_name: str, handler: Callable[[DomainEvent], None]) -> None: ...

    def publish(
        self,
        event_name: str,
        actor_id: str,
        payload: dict[str, Any] | None = None,
    ) -> None: ...


class InMemoryDomainEventBus:
    """Local synchronous event bus for testing and modular execution."""

    def __init__(self) -> None:
        self._handlers: dict[str, list[Callable[[DomainEvent], None]]] = {}

    def subscribe(self, event_name: str, handler: Callable[[DomainEvent], None]) -> None:
        if event_name not in self._handlers:
            self._handlers[event_name] = []
        self._handlers[event_name].append(handler)

    def publish(
        self,
        event_name: str,
        actor_id: str,
        payload: dict[str, Any] | None = None,
    ) -> None:
        evt = DomainEvent(
            event_name=event_name,
            actor_id=actor_id,
            payload=payload or {},
        )
        for handler in self._handlers.get(event_name, []):
            handler(evt)
        # Also notify wildcard listeners if any
        for handler in self._handlers.get("*", []):
            handler(evt)


def setup_notification_event_handlers(
    bus: DomainEventBus,
    notification_service: Any,
) -> None:
    """Consumer subscription handlers that translate domain events into Notifications.

    TODO(contract: domain_events v1): Registered with Person 1's DomainEventBus.
    """

    def on_waitlist_promoted(evt: DomainEvent) -> None:
        promoted_user_id = evt.payload.get("promoted_user_id")
        event_id = evt.payload.get("event_id")
        event_title = evt.payload.get("event_title", "an event")
        if not promoted_user_id or not event_id:
            return

        notification_service.create_notification(
            recipient_id=promoted_user_id,
            type="event",
            actor_id=evt.actor_id,
            actor_name="WardWise Events",
            target_type="event",
            target_id=event_id,
            message_prefix="Spot Confirmed:",
            actor_label="Events",
            message_middle=f"You have been moved off the waitlist for '{event_title}'! Your spot is now confirmed.",
            target_to=f"/events/{event_id}",
            payload=evt.payload,
        )

    def on_event_cancelled(evt: DomainEvent) -> None:
        event_id = evt.payload.get("event_id")
        event_title = evt.payload.get("event_title", "an event")
        attendees = evt.payload.get("attendee_user_ids", [])
        reason = evt.payload.get("reason", "Cancelled by organizer.")
        if not event_id:
            return

        for recipient_id in attendees:
            notification_service.create_notification(
                recipient_id=recipient_id,
                type="event",
                actor_id=evt.actor_id,
                actor_name="Organizer",
                target_type="event",
                target_id=event_id,
                message_prefix="Event Cancelled:",
                actor_label="Notice",
                message_middle=f"'{event_title}' has been cancelled. Reason: {reason}",
                target_to=f"/events/{event_id}",
                payload=evt.payload,
            )

    def on_community_announcement(evt: DomainEvent) -> None:
        community_id = evt.payload.get("community_id")
        community_name = evt.payload.get("community_name", "Community")
        member_ids = evt.payload.get("member_ids", [])
        title = evt.payload.get("title", "New Announcement")

        for recipient_id in member_ids:
            if recipient_id == evt.actor_id:
                continue
            notification_service.create_notification(
                recipient_id=recipient_id,
                type="community",
                actor_id=evt.actor_id,
                actor_name=community_name,
                target_type="community",
                target_id=community_id,
                message_prefix="Announcement:",
                actor_label="Community",
                message_middle=f"New announcement in {community_name}: {title}",
                target_to=f"/community/{community_id}",
                payload=evt.payload,
            )

    bus.subscribe("event.waitlist_promoted", on_waitlist_promoted)
    bus.subscribe("event.cancelled", on_event_cancelled)
    bus.subscribe("community.announcement", on_community_announcement)
