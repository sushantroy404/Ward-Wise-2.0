"""Domain Event Bus contract and consumer subscription handlers for Notifications.

Owned by Person 2 (Communities & Engagement).
Translates system-wide domain events (from communities, events, posts, civic notices)
into user-facing notifications.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Protocol

from app.services.p2_contracts import get_user_lookup_service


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

    # -------------------------------------------------------------------------
    # Event Handlers
    # -------------------------------------------------------------------------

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
            if recipient_id == evt.actor_id:
                continue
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

    def on_event_updated(evt: DomainEvent) -> None:
        event_id = evt.payload.get("event_id")
        event_title = evt.payload.get("event_title", "an event")
        attendees = evt.payload.get("attendee_user_ids", [])
        if not event_id:
            return

        for recipient_id in attendees:
            if recipient_id == evt.actor_id:
                continue
            notification_service.create_notification(
                recipient_id=recipient_id,
                type="event",
                actor_id=evt.actor_id,
                actor_name="Events",
                target_type="event",
                target_id=event_id,
                message_prefix="Event Updated:",
                actor_label="Notice",
                message_middle=f"Details for '{event_title}' have been updated.",
                target_to=f"/events/{event_id}",
                payload=evt.payload,
            )

    def on_reminder_due(evt: DomainEvent) -> None:
        event_id = evt.payload.get("event_id")
        event_title = evt.payload.get("event_title", "an upcoming event")
        attendees = evt.payload.get("attendee_user_ids", [])
        if not event_id:
            return

        for recipient_id in attendees:
            notification_service.create_notification(
                recipient_id=recipient_id,
                type="event",
                actor_id=evt.actor_id,
                actor_name="WardWise Reminder",
                target_type="event",
                target_id=event_id,
                message_prefix="Reminder:",
                actor_label="Reminder",
                message_middle=f"Reminder: '{event_title}' is taking place soon!",
                target_to=f"/events/{event_id}",
                payload=evt.payload,
            )

    def on_rsvp_changed(evt: DomainEvent) -> None:
        event_id = evt.payload.get("event_id")
        event_title = evt.payload.get("event_title", "an event")
        organizer_id = evt.payload.get("organizer_id")
        user_name = evt.payload.get("user_name", "A citizen")
        status = evt.payload.get("status", "going")
        if not organizer_id or organizer_id == evt.actor_id:
            return

        notification_service.create_notification(
            recipient_id=organizer_id,
            type="event",
            actor_id=evt.actor_id,
            actor_name=user_name,
            target_type="event",
            target_id=event_id,
            message_prefix="New RSVP:",
            actor_label="Events",
            message_middle=f"{user_name} is now '{status}' for '{event_title}'.",
            target_to=f"/events/{event_id}",
            payload=evt.payload,
        )

    # -------------------------------------------------------------------------
    # Community Handlers
    # -------------------------------------------------------------------------

    def on_community_join_requested(evt: DomainEvent) -> None:
        community_id = evt.payload.get("community_id")
        community_name = evt.payload.get("community_name", "Community")
        applicant_name = evt.payload.get("user_name", "A citizen")
        admin_ids = evt.payload.get("admin_ids", [])

        for admin_id in admin_ids:
            notification_service.create_notification(
                recipient_id=admin_id,
                type="community",
                actor_id=evt.actor_id,
                actor_name=applicant_name,
                target_type="community",
                target_id=community_id,
                message_prefix="Join Request:",
                actor_label="Community",
                message_middle=f"{applicant_name} requested to join '{community_name}'.",
                target_to=f"/communities/{community_id}",
                payload=evt.payload,
            )

    def on_community_join_approved(evt: DomainEvent) -> None:
        community_id = evt.payload.get("community_id")
        community_name = evt.payload.get("community_name", "Community")
        recipient_id = evt.payload.get("candidate_user_id") or evt.payload.get("user_id")
        if not recipient_id:
            return

        notification_service.create_notification(
            recipient_id=recipient_id,
            type="community",
            actor_id=evt.actor_id,
            actor_name=community_name,
            target_type="community",
            target_id=community_id,
            message_prefix="Request Approved:",
            actor_label="Community",
            message_middle=f"Your request to join '{community_name}' has been approved!",
            target_to=f"/communities/{community_id}",
            payload=evt.payload,
        )

    def on_community_role_changed(evt: DomainEvent) -> None:
        community_id = evt.payload.get("community_id")
        community_name = evt.payload.get("community_name", "Community")
        target_user_id = evt.payload.get("target_user_id") or evt.payload.get("user_id")
        new_role = evt.payload.get("new_role", "member")
        if not target_user_id:
            return

        notification_service.create_notification(
            recipient_id=target_user_id,
            type="community",
            actor_id=evt.actor_id,
            actor_name=community_name,
            target_type="community",
            target_id=community_id,
            message_prefix="Role Changed:",
            actor_label="Community",
            message_middle=f"Your role in '{community_name}' has been changed to {new_role}.",
            target_to=f"/communities/{community_id}",
            payload=evt.payload,
        )

    def on_community_banned(evt: DomainEvent) -> None:
        community_id = evt.payload.get("community_id")
        community_name = evt.payload.get("community_name", "Community")
        target_user_id = evt.payload.get("target_user_id") or evt.payload.get("user_id")
        reason = evt.payload.get("reason", "Violation of community rules.")
        if not target_user_id:
            return

        notification_service.create_notification(
            recipient_id=target_user_id,
            type="community",
            actor_id=evt.actor_id,
            actor_name=community_name,
            target_type="community",
            target_id=community_id,
            message_prefix="Access Suspended:",
            actor_label="Moderation",
            message_middle=f"You have been banned from '{community_name}'. Reason: {reason}",
            target_to="/communities",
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
                type="announcement",
                actor_id=evt.actor_id,
                actor_name=community_name,
                target_type="community",
                target_id=community_id,
                message_prefix="Announcement:",
                actor_label="Community",
                message_middle=f"New announcement in '{community_name}': {title}",
                target_to=f"/communities/{community_id}",
                payload=evt.payload,
            )

    # -------------------------------------------------------------------------
    # Post Interactions (Comment / Reaction / Mention)
    # -------------------------------------------------------------------------

    def on_post_commented(evt: DomainEvent) -> None:
        post_id = evt.payload.get("post_id")
        author_id = evt.payload.get("post_author_id")
        commenter_name = evt.payload.get("commenter_name", "Someone")
        if not post_id or not author_id or author_id == evt.actor_id:
            return

        notification_service.create_notification(
            recipient_id=author_id,
            type="reply",
            actor_id=evt.actor_id,
            actor_name=commenter_name,
            target_type="post",
            target_id=post_id,
            message_prefix="New Comment:",
            actor_label="Post",
            message_middle=f"{commenter_name} commented on your post.",
            target_to=f"/post/{post_id}",
            payload=evt.payload,
        )

    def on_post_reaction(evt: DomainEvent) -> None:
        post_id = evt.payload.get("post_id")
        author_id = evt.payload.get("post_author_id")
        actor_name = evt.payload.get("actor_name", "Someone")
        if not post_id or not author_id or author_id == evt.actor_id:
            return

        notification_service.create_notification(
            recipient_id=author_id,
            type="reaction",
            actor_id=evt.actor_id,
            actor_name=actor_name,
            target_type="post",
            target_id=post_id,
            message_prefix="Reaction:",
            actor_label="Social",
            message_middle=f"{actor_name} reacted to your post.",
            target_to=f"/post/{post_id}",
            payload=evt.payload,
            grouping_window_seconds=3600,
        )

    # -------------------------------------------------------------------------
    # Civic Notice Handlers (from Person 3)
    # -------------------------------------------------------------------------

    def on_notice_published(evt: DomainEvent) -> None:
        # Strictly never notify for unpublished drafts or withdrawn notices
        status = evt.payload.get("status", "published")
        is_published = evt.payload.get("is_published", True)
        is_withdrawn = evt.payload.get("is_withdrawn", False)
        if status != "published" or not is_published or is_withdrawn:
            return

        notice_id = evt.payload.get("notice_id")
        if not notice_id:
            return

        title = evt.payload.get("title", "Official Notice")
        issuer = evt.payload.get("issuer_name", "Ward Office")
        ward_number = evt.payload.get("ward_number")
        authority_id = evt.payload.get("authority_id") or evt.actor_id

        # Resolve recipients: explicit list, or resolve by ward/authority
        recipients = list(evt.payload.get("recipient_user_ids") or [])
        if not recipients:
            user_lookup = get_user_lookup_service()
            if ward_number is not None:
                recipients.extend(user_lookup.list_users_by_ward(ward_number))
            if authority_id:
                recipients.extend(user_lookup.list_authority_followers(authority_id))
            recipients = list(dict.fromkeys(recipients))  # Deduplicate

        for recipient_id in recipients:
            if recipient_id == evt.actor_id:
                continue
            notification_service.create_notification(
                recipient_id=recipient_id,
                type="civic",
                actor_id=evt.actor_id,
                actor_name=issuer,
                target_type="notice",
                target_id=notice_id,
                message_prefix="Official Notice:",
                actor_label="Ward Office",
                message_middle=f"{issuer} issued a new civic notice: '{title}'.",
                target_to=f"/notices/{notice_id}",
                payload=evt.payload,
                idempotent=True,
            )

    def on_notice_deadline_approaching(evt: DomainEvent) -> None:
        # Strictly never notify for unpublished drafts or withdrawn notices
        status = evt.payload.get("status", "published")
        is_published = evt.payload.get("is_published", True)
        is_withdrawn = evt.payload.get("is_withdrawn", False)
        if status != "published" or not is_published or is_withdrawn:
            return

        notice_id = evt.payload.get("notice_id")
        if not notice_id:
            return

        title = evt.payload.get("title", "Official Notice")
        days_remaining = evt.payload.get("days_remaining", 1)
        issuer = evt.payload.get("issuer_name", "Ward Office")
        ward_number = evt.payload.get("ward_number")
        authority_id = evt.payload.get("authority_id") or evt.actor_id

        recipients = list(evt.payload.get("recipient_user_ids") or [])
        if not recipients:
            user_lookup = get_user_lookup_service()
            if ward_number is not None:
                recipients.extend(user_lookup.list_users_by_ward(ward_number))
            if authority_id:
                recipients.extend(user_lookup.list_authority_followers(authority_id))
            recipients = list(dict.fromkeys(recipients))

        target_id = f"deadline-{notice_id}-{days_remaining}d"
        for recipient_id in recipients:
            if recipient_id == evt.actor_id:
                continue
            notification_service.create_notification(
                recipient_id=recipient_id,
                type="civic",
                actor_id=evt.actor_id,
                actor_name=issuer,
                target_type="notice",
                target_id=target_id,
                message_prefix="Deadline Approaching:",
                actor_label="Civic Notice",
                message_middle=f"Deadline approaching for notice '{title}': {days_remaining} day(s) remaining.",
                target_to=f"/notices/{notice_id}",
                payload=evt.payload,
                grouping_window_seconds=86400,
                idempotent=True,
            )

    def on_notice_withdrawn(evt: DomainEvent) -> None:
        """Handle notice withdrawal by cleaning up any associated notifications."""
        notice_id = evt.payload.get("notice_id")
        if not notice_id:
            return
        notification_service.remove_notifications_for_target(
            target_type="notice",
            target_id=notice_id,
        )

    # -------------------------------------------------------------------------
    # Grievance Lifecycle Handlers (Phase 10: Hello Sarkar / Citizen Grievances)
    # STRICT PRIVACY INVARIANT:
    # 1. Payloads and notification bodies MUST ONLY contain IDs and safe status tokens.
    # 2. NEVER include raw grievance content, title, description, or complaint text.
    # 3. Visible strictly and exclusively to the owner (recipient_id = owner_id).
    # -------------------------------------------------------------------------

    def on_grievance_draft_ready(evt: DomainEvent) -> None:
        """Handle grievance.draft_ready event."""
        grievance_id = evt.payload.get("grievance_id") or evt.payload.get("id")
        owner_id = (
            evt.payload.get("owner_id")
            or evt.payload.get("citizen_id")
            or evt.payload.get("user_id")
            or evt.payload.get("recipient_id")
        )
        if not grievance_id or not owner_id:
            return

        # Explicit allowlist of IDs/tokens only - never copy text/description from evt.payload
        safe_payload: dict[str, Any] = {
            "grievance_id": str(grievance_id),
        }
        if draft_id := evt.payload.get("draft_id"):
            safe_payload["draft_id"] = str(draft_id)
        if tracking_token := evt.payload.get("tracking_token"):
            safe_payload["tracking_token"] = str(tracking_token)

        notification_service.create_notification(
            recipient_id=str(owner_id),
            type="grievance",
            actor_id=evt.actor_id or "system",
            actor_name="Hello Sarkar",
            target_type="grievance",
            target_id=f"draft-{grievance_id}",
            message_prefix="Grievance Draft:",
            actor_label="Grievance Desk",
            message_middle=f"Your grievance draft (ID: {grievance_id}) is saved and ready for review.",
            context_label="Hello Sarkar",
            target_to=f"/hello-sarkar?draft_id={grievance_id}",
            payload=safe_payload,
            idempotent=True,
        )

    def on_grievance_exported(evt: DomainEvent) -> None:
        """Handle grievance.exported event."""
        grievance_id = evt.payload.get("grievance_id") or evt.payload.get("id")
        owner_id = (
            evt.payload.get("owner_id")
            or evt.payload.get("citizen_id")
            or evt.payload.get("user_id")
            or evt.payload.get("recipient_id")
        )
        if not grievance_id or not owner_id:
            return

        safe_payload: dict[str, Any] = {
            "grievance_id": str(grievance_id),
        }
        if export_id := evt.payload.get("export_id"):
            safe_payload["export_id"] = str(export_id)
        if format_type := evt.payload.get("format"):
            safe_payload["format"] = str(format_type)

        target_suffix = str(evt.payload.get("export_id") or "doc")
        notification_service.create_notification(
            recipient_id=str(owner_id),
            type="grievance",
            actor_id=evt.actor_id or "system",
            actor_name="Hello Sarkar",
            target_type="grievance",
            target_id=f"export-{grievance_id}-{target_suffix}",
            message_prefix="Grievance Exported:",
            actor_label="Grievance Desk",
            message_middle=f"Your grievance dossier (ID: {grievance_id}) has been exported successfully.",
            context_label="Hello Sarkar",
            target_to=f"/hello-sarkar/{grievance_id}",
            payload=safe_payload,
            idempotent=True,
        )

    def on_grievance_status_updated(evt: DomainEvent) -> None:
        """Handle grievance.status_updated event."""
        grievance_id = evt.payload.get("grievance_id") or evt.payload.get("id")
        owner_id = (
            evt.payload.get("owner_id")
            or evt.payload.get("citizen_id")
            or evt.payload.get("user_id")
            or evt.payload.get("recipient_id")
        )
        if not grievance_id or not owner_id:
            return

        status = evt.payload.get("status") or evt.payload.get("new_status") or "updated"

        safe_payload: dict[str, Any] = {
            "grievance_id": str(grievance_id),
            "status": str(status),
        }
        if previous_status := evt.payload.get("previous_status"):
            safe_payload["previous_status"] = str(previous_status)
        if tracking_token := evt.payload.get("tracking_token"):
            safe_payload["tracking_token"] = str(tracking_token)

        notification_service.create_notification(
            recipient_id=str(owner_id),
            type="grievance",
            actor_id=evt.actor_id or "system",
            actor_name=evt.payload.get("issuer_name") or "Hello Sarkar",
            target_type="grievance",
            target_id=f"status-{grievance_id}-{status}",
            message_prefix="Grievance Update:",
            actor_label="Ward Office",
            message_middle=f"Status for grievance (ID: {grievance_id}) updated to {status}.",
            context_label="Hello Sarkar",
            target_to=f"/hello-sarkar/{grievance_id}",
            payload=safe_payload,
            idempotent=True,
        )

    # -------------------------------------------------------------------------
    # Register handlers with Event Bus
    # -------------------------------------------------------------------------
    bus.subscribe("event.waitlist_promoted", on_waitlist_promoted)
    bus.subscribe("waitlist.promoted", on_waitlist_promoted)
    bus.subscribe("event.cancelled", on_event_cancelled)
    bus.subscribe("event.updated", on_event_updated)
    bus.subscribe("reminder.due", on_reminder_due)
    bus.subscribe("rsvp.changed", on_rsvp_changed)

    bus.subscribe("community.join_requested", on_community_join_requested)
    bus.subscribe("community.join_approved", on_community_join_approved)
    bus.subscribe("community.role_changed", on_community_role_changed)
    bus.subscribe("community.banned", on_community_banned)
    bus.subscribe("community.announcement", on_community_announcement)

    bus.subscribe("post.commented", on_post_commented)
    bus.subscribe("post.reaction", on_post_reaction)
    bus.subscribe("notice.published", on_notice_published)
    bus.subscribe("notice.deadline_approaching", on_notice_deadline_approaching)
    bus.subscribe("notice.withdrawn", on_notice_withdrawn)

    # Grievance lifecycle subscriptions (Phase 10)
    bus.subscribe("grievance.draft_ready", on_grievance_draft_ready)
    bus.subscribe("grievance.exported", on_grievance_exported)
    bus.subscribe("grievance.status_updated", on_grievance_status_updated)
    bus.subscribe("grievance.status_changed", on_grievance_status_updated)
