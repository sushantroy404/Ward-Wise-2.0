"""Read-only RetrievalService contract implementation for AI Q&A context synthesis.

Owned by Person 2 (Communities & Engagement).
Co-owners: Person 3 (AI & Government Services).

Purpose:
Provides Person 3's AI assistant / RAG pipeline with high-precision, read-only search hooks over
Communities and Events, strictly enforcing viewer authorization, visibility isolation, and bounded context tokens.
DO NOT CALL GEMINI OR DUPLICATE AI LOGIC IN THIS MODULE.
"""

from __future__ import annotations

import unicodedata
from typing import Any

from fastapi import Depends
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.modules.communities.models import Community, CommunityMembership
from app.modules.events.models import Event, EventRSVP
from app.services.p2_contracts import (
    AuthenticatedUser,
    RetrievalItemDTO,
    RetrievalServiceProtocol,
    get_db,
    get_optional_user,
)

__all__ = [
    "RetrievalItemDTO",
    "RetrievalServiceProtocol",
    "RetrievalService",
    "get_retrieval_service",
    "normalize_query",
    "MAX_RETRIEVAL_LIMIT",
    "DEFAULT_RETRIEVAL_LIMIT",
    "MAX_SNIPPET_LENGTH",
]

# Enforce bounded result limits and context windows to protect downstream LLM prompts
MAX_RETRIEVAL_LIMIT: int = 20
DEFAULT_RETRIEVAL_LIMIT: int = 5
MAX_SNIPPET_LENGTH: int = 300


def normalize_query(query: str) -> str:
    """Normalize input search string for English and Nepali Devanagari script.

    Standardizes composite characters, halant/virama, and matras.
    """
    if not query:
        return ""
    return unicodedata.normalize("NFC", query.strip())


def _truncate_snippet(text: str, max_chars: int = MAX_SNIPPET_LENGTH) -> str:
    """Clean whitespace and truncate text cleanly with an ellipsis if bounded."""
    clean = " ".join(text.split())
    if len(clean) <= max_chars:
        return clean
    return clean[: max_chars - 3].rstrip() + "..."



class RetrievalService:
    """Pure read-only retrieval service implementing RetrievalServiceProtocol.

    Enforces:
    1. Zero Gemini/LLM dependency (retrieves raw verified facts/snippets only).
    2. Strict visibility authorization (private entities NEVER leak to unauthorized viewers).
    3. Strict bounding on result counts (capped at MAX_RETRIEVAL_LIMIT).
    4. Bounded snippet lengths for token safety.
    """

    def __init__(self, session: Session) -> None:
        self.session = session

    def search_communities(
        self,
        query: str,
        *,
        viewer: AuthenticatedUser | None = None,
        province: str | None = None,
        category: str | None = None,
        limit: int = DEFAULT_RETRIEVAL_LIMIT,
    ) -> list[RetrievalItemDTO]:
        """Retrieve communities visible to the viewer matching query."""
        q = normalize_query(query)
        if len(q) < 2:
            return []

        # Bound the requested limit
        bounded_limit = max(1, min(limit, MAX_RETRIEVAL_LIMIT))

        # Query non-archived communities
        stmt = select(Community).where(Community.is_archived.is_(False))
        if province and province != "all":
            stmt = stmt.where(Community.province == province)
        if category and category != "all":
            stmt = stmt.where(Community.category == category)

        pattern = f"%{q}%"
        stmt = stmt.where(
            or_(
                Community.name.ilike(pattern),
                Community.description.ilike(pattern),
                Community.category.ilike(pattern),
                Community.location_label.ilike(pattern),
            )
        )
        stmt = stmt.order_by(Community.member_count.desc())

        candidates = self.session.scalars(stmt).all()
        results: list[RetrievalItemDTO] = []

        for c in candidates:
            # Visibility evaluation
            if c.access_type == "public":
                pass  # Allowed for all viewers (including anonymous)
            elif c.access_type == "restricted":
                # Restricted: Allowed only for authenticated viewers
                if not viewer:
                    continue
            elif c.access_type == "private":
                # Private: Allowed only for active members or admins/moderators
                if not viewer:
                    continue
                if viewer.role not in ("admin", "moderator"):
                    mem_stmt = select(CommunityMembership).where(
                        CommunityMembership.community_id == c.id,
                        CommunityMembership.user_id == viewer.id,
                        CommunityMembership.status.in_(("joined", "active")),
                    )
                    mem = self.session.scalar(mem_stmt)
                    if not mem:
                        continue
            else:
                continue

            snippet = _truncate_snippet(c.description or f"Active civic community in {c.location_label}.")

            results.append(
                RetrievalItemDTO(
                    id=c.id,
                    title=c.name,
                    snippet=snippet,
                    entity_type="community",
                    url=f"/communities/{c.slug}",
                    location_label=c.location_label,
                    category=c.category,
                    metadata={
                        "slug": c.slug,
                        "member_count": c.member_count,
                        "access_type": c.access_type,
                        "province": c.province,
                    },
                )
            )
            if len(results) >= bounded_limit:
                break

        return results

    def search_events(
        self,
        query: str,
        *,
        viewer: AuthenticatedUser | None = None,
        province: str | None = None,
        category: str | None = None,
        limit: int = DEFAULT_RETRIEVAL_LIMIT,
    ) -> list[RetrievalItemDTO]:
        """Retrieve events visible to the viewer matching query."""
        q = normalize_query(query)
        if len(q) < 2:
            return []

        bounded_limit = max(1, min(limit, MAX_RETRIEVAL_LIMIT))

        # Query non-cancelled events
        stmt = select(Event).where(Event.status != "cancelled")
        if province and province != "all":
            stmt = stmt.where(Event.province == province)
        if category and category != "all":
            stmt = stmt.where(Event.category == category)

        pattern = f"%{q}%"
        stmt = stmt.where(
            or_(
                Event.title.ilike(pattern),
                Event.description.ilike(pattern),
                Event.location.ilike(pattern),
                Event.venue.ilike(pattern),
                Event.category.ilike(pattern),
                Event.location_label.ilike(pattern),
            )
        )
        stmt = stmt.order_by(Event.starts_at.asc())

        candidates = self.session.scalars(stmt).all()
        results: list[RetrievalItemDTO] = []

        for e in candidates:
            # Visibility evaluation
            if e.visibility == "public":
                pass
            elif e.visibility == "restricted":
                if not viewer:
                    continue
            elif e.visibility == "private":
                if not viewer:
                    continue
                if viewer.role not in ("admin", "moderator"):
                    # Allowed if viewer is organizer
                    if e.organizer_user_id == viewer.id:
                        pass
                    # Allowed if viewer is member of host community
                    elif e.community_id:
                        mem_stmt = select(CommunityMembership).where(
                            CommunityMembership.community_id == e.community_id,
                            CommunityMembership.user_id == viewer.id,
                            CommunityMembership.status.in_(("joined", "active")),
                        )
                        mem = self.session.scalar(mem_stmt)
                        if not mem:
                            # Also check RSVP
                            rsvp_stmt = select(EventRSVP).where(
                                EventRSVP.event_id == e.id,
                                EventRSVP.user_id == viewer.id,
                                EventRSVP.status.in_(("going", "interested")),
                            )
                            rsvp = self.session.scalar(rsvp_stmt)
                            if not rsvp:
                                continue
                    else:
                        rsvp_stmt = select(EventRSVP).where(
                            EventRSVP.event_id == e.id,
                            EventRSVP.user_id == viewer.id,
                            EventRSVP.status.in_(("going", "interested")),
                        )
                        rsvp = self.session.scalar(rsvp_stmt)
                        if not rsvp:
                            continue
            else:
                continue

            date_str = e.starts_at.strftime("%Y-%m-%d %H:%M UTC") if e.starts_at else e.date_iso
            venue_str = f"At {e.venue}, {e.location}" if e.venue else f"At {e.location}"
            desc = e.description or "Civic ward event."
            raw_text = f"Scheduled: {date_str} | {venue_str} | {desc}"
            snippet = _truncate_snippet(raw_text)

            results.append(
                RetrievalItemDTO(
                    id=e.id,
                    title=e.title,
                    snippet=snippet,
                    entity_type="event",
                    url=f"/events/{e.slug}",
                    location_label=e.location_label,
                    category=e.category,
                    metadata={
                        "slug": e.slug,
                        "starts_at": e.starts_at.isoformat() if e.starts_at else e.date_iso,
                        "location": e.location,
                        "venue": e.venue,
                        "going_count": e.going_count,
                        "capacity": e.capacity,
                        "visibility": e.visibility,
                    },
                )
            )
            if len(results) >= bounded_limit:
                break

        return results

    def search_all(
        self,
        query: str,
        *,
        viewer: AuthenticatedUser | None = None,
        province: str | None = None,
        category: str | None = None,
        limit_per_domain: int = DEFAULT_RETRIEVAL_LIMIT,
    ) -> list[RetrievalItemDTO]:
        """Aggregate retrieval across visible Communities and Events."""
        comms = self.search_communities(
            query,
            viewer=viewer,
            province=province,
            category=category,
            limit=limit_per_domain,
        )
        events = self.search_events(
            query,
            viewer=viewer,
            province=province,
            category=category,
            limit=limit_per_domain,
        )
        return comms + events


def get_retrieval_service(
    session: Session = Depends(get_db),
) -> RetrievalServiceProtocol:
    """FastAPI dependency provider for RetrievalService."""
    return RetrievalService(session)
