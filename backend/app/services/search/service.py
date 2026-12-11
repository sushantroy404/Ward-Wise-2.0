"""Unified search and autocomplete suggestion service.

Owned by Person 2 (Communities & Engagement).
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.community import Community
from app.models.event import WardEvent
from app.schemas.community import CommunityPostOut
from app.schemas.search import SearchResultsOut, SearchScope, SearchSuggestionOut
from app.services.communities.service import list_communities, post_dto_to_out
from app.services.events.service import list_events
from app.services.p2_contracts import PostServiceProtocol


def search_all(
    db: Session,
    post_service: PostServiceProtocol,
    *,
    query: str,
    scope: SearchScope = "all",
    category: str | None = None,
    province: str | None = None,
    viewer_id: str | None = None,
    limit: int = 20,
) -> SearchResultsOut:
    """Search across communities, events, and posts (via Person 1 post interface)."""
    q = query.strip()

    communities = (
        list_communities(
            db,
            viewer_id=viewer_id,
            category=category,
            province=province,
            query=q,
            limit=limit,
        )
        if scope in ("all", "communities")
        else []
    )
    events = (
        list_events(
            db,
            viewer_id=viewer_id,
            category=category,
            province=province,
            query=q,
            limit=limit,
        )
        if scope in ("all", "events")
        else []
    )

    posts: list[CommunityPostOut] = []
    if scope in ("all", "posts"):
        raw_posts = post_service.search_posts(q, category=category, province=province, limit=limit)
        posts = [post_dto_to_out(p) for p in raw_posts]

    total = len(communities) + len(events) + len(posts)
    return SearchResultsOut(
        query=q,
        scope=scope,
        communities=communities,
        events=events,
        posts=posts,
        total_count=total,
    )


def get_suggestions(
    db: Session, *, query: str, limit: int = 8
) -> list[SearchSuggestionOut]:
    """Return fast autocomplete suggestions across communities and events."""
    q = query.strip()
    suggestions: list[SearchSuggestionOut] = []
    if not q:
        top_comms = db.scalars(
            select(Community)
            .where(Community.is_archived.is_(False))
            .order_by(Community.member_count.desc())
            .limit(limit)
        ).all()
        for c in top_comms:
            suggestions.append(
                SearchSuggestionOut(
                    id=c.id,
                    kind="community",
                    label=c.name,
                    subtitle=f"{c.location_label} · {c.member_count} members",
                    target_to=f"/communities/{c.slug}",
                )
            )
        return suggestions

    pattern = f"%{q}%"
    comms = db.scalars(
        select(Community)
        .where(
            Community.is_archived.is_(False),
            Community.name.ilike(pattern) | Community.location_label.ilike(pattern),
        )
        .order_by(Community.member_count.desc())
        .limit(limit)
    ).all()
    for c in comms:
        suggestions.append(
            SearchSuggestionOut(
                id=c.id,
                kind="community",
                label=c.name,
                subtitle=f"Community · {c.location_label}",
                target_to=f"/communities/{c.slug}",
            )
        )

    remaining = max(0, limit - len(suggestions))
    if remaining > 0:
        events = db.scalars(
            select(WardEvent)
            .where(WardEvent.title.ilike(pattern) | WardEvent.venue.ilike(pattern))
            .order_by(WardEvent.date_iso.asc())
            .limit(remaining)
        ).all()
        for e in events:
            suggestions.append(
                SearchSuggestionOut(
                    id=e.id,
                    kind="event",
                    label=e.title,
                    subtitle=f"Event · {e.date_iso} · {e.venue}",
                    target_to="/events",
                )
            )

    return suggestions[:limit]
