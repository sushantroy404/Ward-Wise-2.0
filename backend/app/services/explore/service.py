"""Explore discovery aggregation service.

Owned by Person 2 (Communities & Engagement).
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.community import Community, CommunityMembership
from app.schemas.community import CommunityPostOut
from app.schemas.explore import (
    ExplorePayloadOut,
    ExplorePersonOut,
    TrendingDiscussionOut,
)
from app.services.communities.service import list_communities, post_dto_to_out
from app.services.events.service import list_events
from app.services.p2_contracts import PostServiceProtocol


_EXPLORE_TO_DOMAIN_CATEGORY = {
    "all": None,
    "civic-roads": "civic",
    "local-economy": "local",
    "education": "education",
    "heritage-culture": "culture",
    "environment": "environment",
}


def get_explore_payload(
    db: Session,
    post_service: PostServiceProtocol,
    *,
    viewer_id: str | None = None,
    category: str = "all",
    province: str | None = None,
    limit: int = 12,
) -> ExplorePayloadOut:
    """Aggregate trending discussions, posts, communities, events, and active people."""
    domain_cat = _EXPLORE_TO_DOMAIN_CATEGORY.get(category, category if category != "all" else None)

    communities = list_communities(
        db,
        viewer_id=viewer_id,
        category=domain_cat,
        province=province,
        limit=limit,
    )
    upcoming_events = list_events(
        db,
        viewer_id=viewer_id,
        category=domain_cat,
        province=province,
        limit=limit,
    )

    raw_posts = post_service.search_posts(
        "",
        category=category if category != "all" else None,
        province=province if province and province != "all" else None,
        limit=limit,
    )
    posts = [post_dto_to_out(p) for p in raw_posts]

    trending = [
        TrendingDiscussionOut(
            id=f"trend-{c.id}",
            topic_label=c.category.title(),
            title=c.name,
            meta=f"{c.member_count} members · {c.location_label}",
            category=category if category != "all" else "civic-roads",
            province=c.province,
            target_to=f"/communities/{c.slug}",
        )
        for c in communities[:5]
    ]

    # Surface community admins/moderators as suggested civic people to follow
    stmt = (
        select(CommunityMembership, Community)
        .join(Community, Community.id == CommunityMembership.community_id)
        .where(
            CommunityMembership.status == "joined",
            CommunityMembership.role.in_(("admin", "moderator")),
        )
    )
    if domain_cat:
        stmt = stmt.where(Community.category == domain_cat)
    if province and province != "all":
        stmt = stmt.where(Community.province == province)
    seen_users: set[str] = set()
    people: list[ExplorePersonOut] = []
    for membership, comm in db.execute(stmt.limit(limit * 2)).all():
        if membership.user_id in seen_users or membership.user_id == viewer_id:
            continue
        seen_users.add(membership.user_id)
        people.append(
            ExplorePersonOut(
                id=membership.user_id,
                name=membership.user_name,
                role_label=membership.role_label or f"{comm.name} {membership.role.title()}",
                location_label=membership.location_label or comm.location_label,
                province=comm.province,
                category=category if category != "all" else "civic-roads",
                avatar_url=membership.user_avatar_url,
                profile_to=f"/profile/{membership.user_id}",
            )
        )
        if len(people) >= limit:
            break

    return ExplorePayloadOut(
        trending=trending,
        posts=posts,
        communities=communities,
        upcoming_events=upcoming_events,
        people=people,
    )
