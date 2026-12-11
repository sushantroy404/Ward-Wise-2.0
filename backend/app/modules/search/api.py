"""FastAPI REST router for Unified Search and Autocomplete Suggestions.

Owned by Person 2 (Communities & Engagement).
Export name: `router` (unregistered in central router until Person 1 lands routing).
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.modules.search.schemas import (
    SearchCommunityResult,
    SearchEventResult,
    SearchNoticeResult,
    SearchPostResult,
    SearchUserResult,
    SuggestionItem,
    SuggestionResponse,
    UnifiedSearchResponse,
)
from app.modules.search.service import SearchService
from app.services.p2_contracts import (
    AuthenticatedUser,
    NoticeReadServiceProtocol,
    PostServiceProtocol,
    UserLookupProtocol,
    get_db,
    get_notice_read_service,
    get_optional_user,
    get_post_service,
    get_user_lookup_service,
)

router = APIRouter(prefix="/search", tags=["search"])


def get_db_session() -> Any:
    # TODO(contract: db_session v1): Wire to Person 1 get_db dependency
    return get_db()


@router.get("", response_model=UnifiedSearchResponse)
def unified_search_endpoint(
    q: str = Query(..., min_length=2, max_length=100, description="Search query string (min 2 chars)"),
    type: str = Query(default="all", pattern="^(all|communities|events|users|posts|notices)$"),
    category: str | None = Query(default=None, description="Filter by domain or category"),
    province: str | None = Query(default=None, description="Filter by province"),
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db_session),
    viewer: AuthenticatedUser | None = Depends(get_optional_user),
    post_service: PostServiceProtocol = Depends(get_post_service),
    user_lookup: UserLookupProtocol = Depends(get_user_lookup_service),
    notice_read_service: NoticeReadServiceProtocol = Depends(get_notice_read_service),
) -> UnifiedSearchResponse:
    """Unified cross-domain search across Communities, Events, Users, and Posts.

    Enforces minimum query length, SQL pattern escaping, Unicode Devanagari normalization,
    and visibility filtering (private communities/events hidden unless authorized).
    """
    service = SearchService(
        db,
        post_service=post_service,
        user_lookup=user_lookup,
        notice_read_service=notice_read_service,
    )

    comms_out: list[SearchCommunityResult] = []
    events_out: list[SearchEventResult] = []
    users_out: list[SearchUserResult] = []
    posts_out: list[SearchPostResult] = []
    notices_out: list[SearchNoticeResult] = []

    if type in ("all", "communities"):
        comms = service.search_communities(
            q,
            province=province,
            category=category,
            limit=limit,
            viewer=viewer,
        )
        comms_out = [SearchCommunityResult.model_validate(c) for c in comms]

    if type in ("all", "events"):
        events = service.search_events(
            q,
            province=province,
            category=category,
            limit=limit,
            viewer=viewer,
        )
        events_out = [
            SearchEventResult(
                id=e.id,
                slug=e.slug,
                title=e.title,
                description=e.description[:200],
                category=e.category,
                starts_at=e.starts_at.isoformat() if e.starts_at else "",
                date_iso=e.date_iso,
                location=e.location,
                location_label=e.location_label,
                province=e.province,
                going_count=e.going_count,
                visibility=e.visibility,
            )
            for e in events
        ]

    if type in ("all", "users"):
        users = service.search_users(q, limit=limit)
        users_out = [
            SearchUserResult(
                id=u.id,
                name=u.name,
                avatar_url=u.avatar_url,
                ward_label=u.ward_label,
                role=u.role,
            )
            for u in users
        ]

    if type in ("all", "posts"):
        if service.post_service:
            posts = service.post_service.search_posts(
                q,
                province=province,
                category=category,
                limit=limit,
            )
            posts_out = [
                SearchPostResult(
                    id=p.id,
                    content=p.content,
                    author_name=p.author_name,
                    community_id=p.community_id,
                    community_name=p.community_name,
                    location_label=p.location_label,
                    created_at=p.created_at.isoformat() if p.created_at else "",
                    like_count=p.like_count,
                    comment_count=p.comment_count,
                    category=p.category,
                )
                for p in posts
                if p.visibility != "draft"
            ]

    if type in ("all", "notices"):
        notices = service.search_notices(q, province=province, limit=limit)
        notices_out = [
            SearchNoticeResult(
                id=n.id,
                title=f"Notice from {n.author_name}",
                content=n.content,
                author_name=n.author_name,
                location_label=n.location_label,
                created_at=n.created_at.isoformat() if n.created_at else "",
                media_url=n.media_url,
                category="government_notice",
            )
            for n in notices
        ]

    total = len(comms_out) + len(events_out) + len(users_out) + len(posts_out) + (len(notices_out) if type == "notices" else 0)

    return UnifiedSearchResponse(
        query=q,
        total_results=total,
        communities=comms_out,
        events=events_out,
        users=users_out,
        posts=posts_out,
        notices=notices_out,
    )


@router.get("/suggest", response_model=SuggestionResponse)
def suggest_endpoint(
    q: str = Query(..., min_length=2, max_length=100, description="Autocomplete query prefix"),
    limit: int = Query(default=8, ge=1, le=20),
    db: Session = Depends(get_db_session),
    viewer: AuthenticatedUser | None = Depends(get_optional_user),
    post_service: PostServiceProtocol = Depends(get_post_service),
    user_lookup: UserLookupProtocol = Depends(get_user_lookup_service),
    notice_read_service: NoticeReadServiceProtocol = Depends(get_notice_read_service),
) -> SuggestionResponse:
    """Fast autocomplete suggestions across communities, events, and civic users."""
    service = SearchService(
        db,
        post_service=post_service,
        user_lookup=user_lookup,
        notice_read_service=notice_read_service,
    )
    raw_suggestions = service.suggest(q, limit=limit, viewer=viewer)
    items = [SuggestionItem(**s) for s in raw_suggestions]
    return SuggestionResponse(query=q, suggestions=items)
