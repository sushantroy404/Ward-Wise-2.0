"""Search and Suggestions Service for Communities, Events, and Posts.

Owned by Person 2 (Communities & Engagement).

PostgreSQL Indexing & Optimization Strategy:
--------------------------------------------
1. Full-Text Search (tsvector + GIN):
   - Postgres `to_tsvector('english', ...)` provides stemmed lexeme matching.
   - Recommended GIN index on Communities:
       CREATE INDEX idx_communities_fts ON communities
       USING GIN (to_tsvector('english', coalesce(name, '') || ' ' || coalesce(description, '')));
   - Recommended GIN index on Events:
       CREATE INDEX idx_events_fts ON ward_events
       USING GIN (to_tsvector('english', coalesce(title, '') || ' ' || coalesce(description, '') || ' ' || coalesce(location, '')));

2. Trigram Matching (pg_trgm + GIN):
   - Used for typo-tolerant fuzzy suggestions and prefix autocomplete.
   - Required extension:
       CREATE EXTENSION IF NOT EXISTS pg_trgm;
   - Trigram index on Communities name:
       CREATE INDEX idx_communities_name_trgm ON communities USING GIN (name gin_trgm_ops);
   - Trigram index on Events title:
       CREATE INDEX idx_events_title_trgm ON ward_events USING GIN (title gin_trgm_ops);

3. Cross-Domain Federation:
   - Communities and Events are searched directly via SQLAlchemy with ILIKE/tsvector.
   - Posts are federated through Person 1's canonical PostService via `PostServiceProtocol.search_posts`.
"""

from __future__ import annotations

from typing import Any, Sequence

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.modules.communities.models import Community
from app.modules.events.models import Event
from app.services.p2_contracts import (
    CanonicalPostDTO,
    PostServiceProtocol,
    get_post_service,
)


class SearchService:
    """Coordinates search queries and autocomplete suggestions across Communities, Events, and Posts."""

    def __init__(
        self,
        session: Session,
        post_service: PostServiceProtocol | None = None,
    ) -> None:
        self.session = session
        self.post_service = post_service or get_post_service()

    def search_communities(
        self,
        query: str,
        *,
        province: str | None = None,
        category: str | None = None,
        limit: int = 20,
    ) -> Sequence[Community]:
        """Search communities by name, slug, description, or topic."""
        q = query.strip()
        if not q:
            return []

        pattern = f"%{q}%"
        stmt = select(Community).where(
            or_(
                Community.name.ilike(pattern),
                Community.slug.ilike(pattern),
                Community.description.ilike(pattern),
                Community.location_label.ilike(pattern),
            )
        )

        if province:
            stmt = stmt.where(Community.province == province)
        if category and category != "all":
            stmt = stmt.where(Community.category == category)

        stmt = stmt.order_by(Community.member_count.desc()).limit(limit)
        return self.session.scalars(stmt).all()

    def search_events(
        self,
        query: str,
        *,
        province: str | None = None,
        category: str | None = None,
        limit: int = 20,
    ) -> Sequence[Event]:
        """Search published events by title, description, location, or venue."""
        q = query.strip()
        if not q:
            return []

        pattern = f"%{q}%"
        stmt = select(Event).where(
            Event.status != "cancelled",
            or_(
                Event.title.ilike(pattern),
                Event.description.ilike(pattern),
                Event.location.ilike(pattern),
                Event.venue.ilike(pattern),
                Event.location_label.ilike(pattern),
            ),
        )

        if province:
            stmt = stmt.where(Event.province == province)
        if category and category != "all":
            stmt = stmt.where(Event.category == category)

        stmt = stmt.order_by(Event.starts_at.asc()).limit(limit)
        return self.session.scalars(stmt).all()

    def suggest(
        self,
        query: str,
        *,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        """Instant autocomplete suggestions across communities and events."""
        q = query.strip()
        if not q:
            return []

        suggestions: list[dict[str, Any]] = []
        half = max(1, limit // 2)

        # 1. Community suggestions
        comms = self.search_communities(q, limit=half)
        for c in comms:
            suggestions.append(
                {
                    "type": "community",
                    "id": c.id,
                    "title": c.name,
                    "slug": c.slug,
                    "category": c.category,
                    "subtitle": f"{c.member_count} members · {c.province or 'All Nepal'}",
                    "url": f"/communities/{c.slug}",
                }
            )

        # 2. Event suggestions
        remaining = limit - len(suggestions)
        if remaining > 0:
            events = self.search_events(q, limit=remaining)
            for e in events:
                suggestions.append(
                    {
                        "type": "event",
                        "id": e.id,
                        "title": e.title,
                        "slug": e.slug,
                        "category": e.category,
                        "subtitle": f"📅 {e.date_iso} · {e.location_label}",
                        "url": f"/events/{e.id}",
                    }
                )

        return suggestions

    def search_all(
        self,
        query: str,
        *,
        province: str | None = None,
        category: str | None = None,
        limit_per_domain: int = 10,
    ) -> dict[str, Any]:
        """Unified cross-domain search across Communities, Events, and Canonical Posts."""
        q = query.strip()
        if not q:
            return {"communities": [], "events": [], "posts": []}

        communities = self.search_communities(
            q, province=province, category=category, limit=limit_per_domain
        )
        events = self.search_events(
            q, province=province, category=category, limit=limit_per_domain
        )

        # Post search via Person 1 canonical post service
        # TODO(contract: posts_interface v1): PostService.search_posts hook
        posts: list[CanonicalPostDTO] = []
        if self.post_service:
            posts = self.post_service.search_posts(
                q, province=province, category=category, limit=limit_per_domain
            )

        return {
            "communities": communities,
            "events": events,
            "posts": posts,
        }
