"""Search and Suggestions Service for Communities, Events, Users, and Posts.

Owned by Person 2 (Communities & Engagement).

PostgreSQL Indexing & Optimization Strategy:
--------------------------------------------
1. Full-Text Search (tsvector + GIN):
   - Postgres `to_tsvector('english', ...)` provides stemmed lexeme matching.
   - GIN index on Communities:
       CREATE INDEX idx_communities_fts ON communities
       USING GIN (to_tsvector('english', coalesce(name, '') || ' ' || coalesce(description, '')));
   - GIN index on Events:
       CREATE INDEX idx_events_fts ON ward_events
       USING GIN (to_tsvector('english', coalesce(title, '') || ' ' || coalesce(description, '') || ' ' || coalesce(location, '')));

2. Trigram Matching (pg_trgm + GIN):
   - Used for typo-tolerant fuzzy suggestions and prefix autocomplete.
   - Extension:
       CREATE EXTENSION IF NOT EXISTS pg_trgm;
   - Trigram index on Communities name:
       CREATE INDEX idx_communities_name_trgm ON communities USING GIN (name gin_trgm_ops);
   - Trigram index on Events title:
       CREATE INDEX idx_events_title_trgm ON ward_events USING GIN (title gin_trgm_ops);

3. Cross-Domain Federation:
   - Communities and Events are searched directly via SQLAlchemy with escaped ILIKE.
   - Users are federated via Person 1's user lookup contract.
   - Posts are federated through Person 1's canonical PostService via `PostServiceProtocol.search_posts`.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any, Sequence

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.modules.communities.models import Community, CommunityMembership
from app.modules.events.models import Event
from app.services.p2_contracts import (
    AuthenticatedUser,
    CanonicalPostDTO,
    NoticeReadServiceProtocol,
    PostServiceProtocol,
    UserLookupProtocol,
    UserSearchResultDTO,
    get_notice_read_service,
    get_post_service,
    get_user_lookup_service,
)


def normalize_query(query: str) -> str:
    """Normalize input search string for English and Nepali Devanagari script.

    - NFC normalization standardizes composite characters, halant/virama, and matras.
    - Strips leading/trailing whitespace.
    """
    if not query:
        return ""
    normalized = unicodedata.normalize("NFC", query.strip())
    return normalized


def escape_sql_like(value: str) -> str:
    """Escape special characters that alter SQL LIKE pattern matching."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class SearchService:
    """Coordinates search queries and autocomplete suggestions across Communities, Events, Users, and Posts."""

    def __init__(
        self,
        session: Session,
        post_service: PostServiceProtocol | None = None,
        user_lookup: UserLookupProtocol | None = None,
        notice_read_service: NoticeReadServiceProtocol | None = None,
    ) -> None:
        self.session = session
        self.post_service = post_service or get_post_service()
        self.user_lookup = user_lookup or get_user_lookup_service()
        self.notice_read_service = notice_read_service or get_notice_read_service()

    def search_communities(
        self,
        query: str,
        *,
        province: str | None = None,
        category: str | None = None,
        limit: int = 20,
        viewer: AuthenticatedUser | None = None,
    ) -> Sequence[Community]:
        """Search communities by name, slug, description, or location, with visibility filtering."""
        q = normalize_query(query)
        if len(q) < 2:
            return []

        pattern = f"%{escape_sql_like(q)}%"
        stmt = select(Community).where(
            or_(
                Community.name.ilike(pattern),
                Community.slug.ilike(pattern),
                Community.description.ilike(pattern),
                Community.location_label.ilike(pattern),
            )
        )

        if province and province != "all":
            stmt = stmt.where(Community.province == province)
        if category and category != "all":
            stmt = stmt.where(Community.category == category)

        raw_results = self.session.scalars(stmt.order_by(Community.member_count.desc()).limit(limit * 2)).all()

        # Visibility filtering: private communities only visible to active members/admins
        visible: list[Community] = []
        for c in raw_results:
            if c.visibility == "private":
                if not viewer:
                    continue
                mem_stmt = select(CommunityMembership).where(
                    CommunityMembership.community_id == c.id,
                    CommunityMembership.user_id == viewer.id,
                    CommunityMembership.status == "joined",
                )
                mem = self.session.scalar(mem_stmt)
                if not mem and viewer.role not in ("admin", "moderator"):
                    continue
            visible.append(c)
            if len(visible) >= limit:
                break

        return visible

    def search_events(
        self,
        query: str,
        *,
        province: str | None = None,
        category: str | None = None,
        limit: int = 20,
        viewer: AuthenticatedUser | None = None,
    ) -> Sequence[Event]:
        """Search published events by title, description, location, or venue, with visibility filtering."""
        q = normalize_query(query)
        if len(q) < 2:
            return []

        pattern = f"%{escape_sql_like(q)}%"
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

        if province and province != "all":
            stmt = stmt.where(Event.province == province)
        if category and category != "all":
            stmt = stmt.where(Event.category == category)

        raw_results = self.session.scalars(stmt.order_by(Event.starts_at.asc()).limit(limit * 2)).all()

        # Visibility filtering
        visible: list[Event] = []
        for e in raw_results:
            if e.visibility == "private":
                if not viewer:
                    continue
                if e.organizer_user_id != viewer.id and viewer.role not in ("admin", "moderator"):
                    if e.community_id:
                        mem_stmt = select(CommunityMembership).where(
                            CommunityMembership.community_id == e.community_id,
                            CommunityMembership.user_id == viewer.id,
                            CommunityMembership.status == "joined",
                        )
                        mem = self.session.scalar(mem_stmt)
                        if not mem:
                            continue
                    else:
                        continue
            visible.append(e)
            if len(visible) >= limit:
                break

        return visible

    def search_users(
        self,
        query: str,
        *,
        limit: int = 10,
    ) -> list[UserSearchResultDTO]:
        """Search users via Person 1 user lookup contract."""
        q = normalize_query(query)
        if len(q) < 2 or not self.user_lookup:
            return []
        return self.user_lookup.search_users(q, limit=limit)

    def search_notices(
        self,
        query: str,
        *,
        province: str | None = None,
        limit: int = 10,
    ) -> list[CanonicalPostDTO]:
        """Search published government notices exclusively via Person 1's canonical PostService hook."""
        q = normalize_query(query)
        if len(q) < 2 or not self.post_service:
            return []

        # Strictly query PostService search hook with category="government_notice"
        results = self.post_service.search_posts(
            q,
            province=province,
            category="government_notice",
            limit=limit * 2,
        )
        # Ensure unpublished drafts and withdrawn notices are never leaked
        filtered: list[CanonicalPostDTO] = []
        for p in results:
            if p.visibility in ("draft", "withdrawn") or getattr(p, "status", None) == "withdrawn":
                continue
            if self.notice_read_service:
                meta = self.notice_read_service.get_notice(p.id)
                if meta and (meta.status != "published" or getattr(meta, "is_withdrawn", False)):
                    continue
            filtered.append(p)
            if len(filtered) >= limit:
                break
        return filtered

    def suggest(
        self,
        query: str,
        *,
        limit: int = 10,
        viewer: AuthenticatedUser | None = None,
    ) -> list[dict[str, Any]]:
        """Instant autocomplete suggestions across communities, events, users, and notices."""
        q = normalize_query(query)
        if len(q) < 2:
            return []

        suggestions: list[dict[str, Any]] = []
        slot_per_domain = max(2, limit // 3)

        # 1. Community suggestions
        comms = self.search_communities(q, limit=slot_per_domain, viewer=viewer)
        for c in comms:
            suggestions.append(
                {
                    "type": "community",
                    "id": c.id,
                    "title": c.name,
                    "slug": c.slug,
                    "category": c.category,
                    "subtitle": f"{c.member_count} members · {c.location_label}",
                    "url": f"/communities/{c.slug}",
                }
            )

        # 2. Event suggestions
        events = self.search_events(q, limit=slot_per_domain, viewer=viewer)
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

        # 3. User suggestions
        if len(suggestions) < limit and self.user_lookup:
            users = self.search_users(q, limit=min(slot_per_domain, limit - len(suggestions)))
            for u in users:
                suggestions.append(
                    {
                        "type": "user",
                        "id": u.id,
                        "title": u.name,
                        "slug": None,
                        "category": u.role,
                        "subtitle": f"{u.role.title()} · {u.ward_label or 'Citizen'}",
                        "url": f"/profile/{u.id}",
                    }
                )

        # 4. Notice suggestions (via PostService search hook)
        if len(suggestions) < limit and self.post_service:
            notices = self.search_notices(q, limit=limit - len(suggestions))
            for n in notices:
                suggestions.append(
                    {
                        "type": "notice",
                        "id": n.id,
                        "title": n.content[:60],
                        "slug": None,
                        "category": "government_notice",
                        "subtitle": f"Notice · {n.author_name}",
                        "url": f"/notices/{n.id}",
                    }
                )

        return suggestions[:limit]

    def search_all(
        self,
        query: str,
        *,
        province: str | None = None,
        category: str | None = None,
        limit_per_domain: int = 10,
        viewer: AuthenticatedUser | None = None,
    ) -> dict[str, Any]:
        """Unified cross-domain search across Communities, Events, Users, and Posts."""
        q = normalize_query(query)
        if len(q) < 2:
            return {"communities": [], "events": [], "users": [], "posts": [], "notices": []}

        communities = self.search_communities(
            q,
            province=province,
            category=category,
            limit=limit_per_domain,
            viewer=viewer,
        )
        events = self.search_events(
            q,
            province=province,
            category=category,
            limit=limit_per_domain,
            viewer=viewer,
        )
        users = self.search_users(q, limit=limit_per_domain)

        posts: list[CanonicalPostDTO] = []
        notices: list[CanonicalPostDTO] = []
        if self.post_service:
            raw_posts = self.post_service.search_posts(
                q,
                province=province,
                category=category,
                limit=limit_per_domain,
            )
            posts = [p for p in raw_posts if p.visibility != "draft"]
            notices = [p for p in posts if p.category == "government_notice"]
            if not notices and (category is None or category in ("all", "government_notice", "civic")):
                notices = self.search_notices(q, province=province, limit=limit_per_domain)

        return {
            "communities": communities,
            "events": events,
            "users": users,
            "posts": posts,
            "notices": notices,
        }
