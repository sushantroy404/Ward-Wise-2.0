"""Search domain service for cross-entity search and instant suggestions.

Design & Indexing Strategy:
- In production (Postgres), full-text search utilizes gin(to_tsvector('nepali_or_english', title || ' ' || description))
  and trigram index via `pg_trgm` extension on `(name gin_trgm_ops)`.
- In SQLite/portable fallback (and test environments), case-insensitive LIKE/substring matching
  is used to guarantee full functionality across environments.
- Integrates with Communities and Events now; PostService hook will be plugged in when available.
"""

from typing import Any, List, Optional
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.modules.communities.models import Community, CommunityVisibility
from backend.app.modules.communities.schemas import CommunityResponse
from backend.app.modules.communities.service import CommunityService
from backend.app.modules.events.models import Event, EventStatus, EventVisibility
from backend.app.modules.events.schemas import EventResponse
from backend.app.modules.events.service import EventService
from backend.app.modules.search.schemas import SearchResponse, SearchResultItem, SuggestionItem


class SearchService:
    """Unified search and suggestions service for communities, events, and posts."""

    def __init__(
        self,
        db: AsyncSession,
        community_service: Optional[CommunityService] = None,
        event_service: Optional[EventService] = None,
        post_service: Optional[Any] = None,
    ) -> None:
        self.db = db
        self.community_service = community_service or CommunityService(db)
        self.event_service = event_service or EventService(db)
        self.post_service = post_service

    async def search(
        self,
        query: str,
        viewer: Optional[Any] = None,
        ward_number: Optional[int] = None,
        limit: int = 10,
    ) -> SearchResponse:
        """Execute unified search across communities and events."""
        clean_q = query.strip()
        if not clean_q:
            return SearchResponse(query=query, total=0, communities=[], events=[], items=[])

        pattern = f"%{clean_q.lower()}%"

        # 1. Search Communities (filtering by visibility)
        comm_stmt = select(Community).where(
            or_(
                func.lower(Community.name).like(pattern),
                func.lower(Community.description).like(pattern),
            )
        )
        if ward_number is not None:
            comm_stmt = comm_stmt.where(Community.ward_number == ward_number)

        comm_res = await self.db.execute(comm_stmt.limit(limit))
        all_comms = comm_res.scalars().all()

        # Visibility filter using community service
        visible_comms: List[CommunityResponse] = []
        for c in all_comms:
            if await self.community_service.can_view_community(c, viewer):
                visible_comms.append(CommunityResponse.model_validate(c))

        # 2. Search Events (published events only)
        event_stmt = select(Event).where(
            Event.status == EventStatus.PUBLISHED,
            or_(
                func.lower(Event.title).like(pattern),
                func.lower(Event.description).like(pattern),
                func.lower(Event.location).like(pattern),
            ),
        )
        if ward_number is not None:
            event_stmt = event_stmt.where(Event.ward_number == ward_number)

        event_res = await self.db.execute(event_stmt.limit(limit))
        events = [EventResponse.model_validate(e) for e in event_res.scalars().all()]

        # 3. Format unified items
        items: List[SearchResultItem] = []
        for c in visible_comms:
            items.append(
                SearchResultItem(
                    id=c.id,
                    type="community",
                    title=c.name,
                    description=c.description[:150],
                    url_slug_or_id=c.slug,
                    ward_number=c.ward_number,
                )
            )

        for e in events:
            items.append(
                SearchResultItem(
                    id=e.id,
                    type="event",
                    title=e.title,
                    description=e.description[:150],
                    url_slug_or_id=e.id,
                    ward_number=e.ward_number,
                )
            )

        total = len(visible_comms) + len(events)
        return SearchResponse(
            query=clean_q,
            total=total,
            communities=visible_comms,
            events=events,
            items=items,
        )

    async def get_suggestions(
        self,
        prefix: str,
        limit: int = 5,
    ) -> List[SuggestionItem]:
        """Fast instant suggestions / autocomplete for search bar."""
        clean_p = prefix.strip()
        if len(clean_p) < 2:
            return []

        pattern = f"{clean_p.lower()}%"
        suggestions: List[SuggestionItem] = []

        # Community name suggestions (public only)
        stmt = (
            select(Community.id, Community.name)
            .where(
                Community.visibility == CommunityVisibility.PUBLIC,
                func.lower(Community.name).like(pattern),
            )
            .limit(limit)
        )
        res = await self.db.execute(stmt)
        for cid, name in res.all():
            suggestions.append(SuggestionItem(text=name, type="community", id=cid))

        # Event title suggestions (published public only)
        if len(suggestions) < limit:
            remaining = limit - len(suggestions)
            estmt = (
                select(Event.id, Event.title)
                .where(
                    Event.status == EventStatus.PUBLISHED,
                    Event.visibility == EventVisibility.PUBLIC,
                    func.lower(Event.title).like(pattern),
                )
                .limit(remaining)
            )
            eres = await self.db.execute(estmt)
            for eid, title in eres.all():
                suggestions.append(SuggestionItem(text=title, type="event", id=eid))

        return suggestions
