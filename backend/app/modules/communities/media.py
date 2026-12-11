"""Media storage and access policy resolution for Communities and Events.

Owned by Person 2 (Communities & Engagement).
Integrates with Person 1's StorageService contract with purpose='community_media'.
"""

from __future__ import annotations

import logging
from typing import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.communities.models import Community, CommunityMembership
from app.modules.events.models import Event, EventRSVP
from app.services.p2_contracts import (
    StorageFileDTO,
    StorageServiceProtocol,
    get_storage_service,
)

logger = logging.getLogger(__name__)

PURPOSE_COMMUNITY_MEDIA = "community_media"


def community_media_access_policy(
    file_dto: StorageFileDTO,
    viewer_id: str | None,
    session: Session,
) -> bool:
    """Access policy checker for 'community_media' storage assets.

    Rules:
    - Public assets (is_private=False) are accessible by everyone (including anonymous viewers).
    - Private assets (is_private=True) require an authenticated viewer.
    - The asset uploader/owner always has access.
    - Community assets: viewer must be an active member, moderator, admin, or owner of the community.
    - Event assets: viewer must be the organizer or confirmed attendee of the event.
    """
    if not file_dto.is_private:
        return True

    if not viewer_id:
        return False

    if file_dto.owner_id == viewer_id:
        return True

    # 1. Check Community authorization
    if file_dto.entity_type == "community" and file_dto.entity_id:
        membership = session.scalar(
            select(CommunityMembership).where(
                CommunityMembership.community_id == file_dto.entity_id,
                CommunityMembership.user_id == viewer_id,
                CommunityMembership.status == "active",
            )
        )
        if membership:
            return True

        # Check if viewer created the community
        community = session.get(Community, file_dto.entity_id)
        if community and community.created_by_user_id == viewer_id:
            return True
        return False

    # 2. Check Event authorization
    if file_dto.entity_type == "event" and file_dto.entity_id:
        event = session.get(Event, file_dto.entity_id)
        if event and event.organizer_user_id == viewer_id:
            return True

        # Check if confirmed attendee
        rsvp = session.scalar(
            select(EventRSVP).where(
                EventRSVP.event_id == file_dto.entity_id,
                EventRSVP.user_id == viewer_id,
                EventRSVP.status.in_(["going", "waitlist"]),
            )
        )
        if rsvp:
            return True
        return False

    return False


class CommunityMediaService:
    """Handles upload and URL resolution for community banners and event attachments."""

    def __init__(
        self,
        session: Session,
        storage: StorageServiceProtocol | None = None,
    ) -> None:
        self.session = session
        self.storage = storage or get_storage_service()

        # Register access policy on storage engine
        self.storage.register_access_policy(
            PURPOSE_COMMUNITY_MEDIA,
            lambda dto, viewer: community_media_access_policy(dto, viewer, self.session),
        )

    def upload_community_cover(
        self,
        community_id: str,
        file_bytes: bytes,
        filename: str,
        content_type: str,
        uploader_id: str,
    ) -> StorageFileDTO:
        community = self.session.get(Community, community_id)
        if not community:
            raise ValueError(f"Community '{community_id}' not found.")

        is_private = community.access_type in ("private", "restricted")
        file_dto = self.storage.upload(
            file_bytes=file_bytes,
            filename=filename,
            content_type=content_type,
            purpose=PURPOSE_COMMUNITY_MEDIA,
            is_private=is_private,
            owner_id=uploader_id,
            entity_type="community",
            entity_id=community.id,
        )
        community.cover_image_url = file_dto.url or file_dto.key
        self.session.add(community)
        self.session.flush()
        return file_dto

    def upload_event_cover(
        self,
        event_id: str,
        file_bytes: bytes,
        filename: str,
        content_type: str,
        uploader_id: str,
    ) -> StorageFileDTO:
        event = self.session.get(Event, event_id)
        if not event:
            raise ValueError(f"Event '{event_id}' not found.")

        is_private = event.visibility == "private"
        file_dto = self.storage.upload(
            file_bytes=file_bytes,
            filename=filename,
            content_type=content_type,
            purpose=PURPOSE_COMMUNITY_MEDIA,
            is_private=is_private,
            owner_id=uploader_id,
            entity_type="event",
            entity_id=event.id,
        )
        event.cover_image_url = file_dto.url or file_dto.key
        self.session.add(event)
        self.session.flush()
        return file_dto

    def resolve_media_url(
        self,
        key_or_url: str | None,
        viewer_id: str | None = None,
    ) -> str | None:
        """Resolve access to a media asset according to privacy policy."""
        return self.storage.resolve_url(key_or_url, viewer_id=viewer_id)
