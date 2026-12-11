"""Explore aggregated discovery and deterministic ranking service.

Owned by Person 2 (Communities & Engagement).
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Any, Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.communities.models import Community
from app.modules.events.models import Event
from app.modules.explore.schemas import (
    ExploreResponse,
    GovernmentNoticeItem,
    SuggestedCommunityItem,
    TrendingCommunityItem,
    UpcomingEventItem,
)
from app.services.p2_contracts import (
    AuthenticatedUser,
    NoticeReadServiceProtocol,
    PostServiceProtocol,
    get_notice_read_service,
    get_post_service,
)


def _compute_trending_score(c: Community) -> float:
    """Deterministic ranking formula for trending communities:

    trending_score = (posts_per_day * 2.0) + member_count
    Tie-breaking: member_count DESC -> created_at DESC -> id ASC
    """
    ppd = float(getattr(c, "posts_per_day", 0.0) or 0.0)
    mc = float(getattr(c, "member_count", 0) or 0)
    return round((ppd * 2.0) + mc, 2)


def _compute_notice_ranking_score(
    item: GovernmentNoticeItem, now: datetime
) -> tuple[float, float, str]:
    """Deterministic ranking formula for government notices:

    1. Base recency (normalized days since publication, max 100)
    2. Deadline proximity boost (imminent deadlines in next 7 days get high urgency)
    3. Priority weight (urgent: +30, important: +15)
    Expired notices are ranked at bottom (-1000).
    """
    created_ts = item.created_at.timestamp() if item.created_at else 0.0

    # Priority boost
    priority_boost = 0.0
    p = (item.priority or "normal").lower()
    if p == "urgent":
        priority_boost = 30.0
    elif p == "important":
        priority_boost = 15.0

    # Deadline proximity boost
    deadline_boost = 0.0
    if item.expiry_date:
        try:
            exp_str = item.expiry_date.replace("Z", "+00:00")
            if len(exp_str) == 10:
                exp_dt = datetime.fromisoformat(exp_str).replace(tzinfo=timezone.utc)
            else:
                exp_dt = datetime.fromisoformat(exp_str)
                if exp_dt.tzinfo is None:
                    exp_dt = exp_dt.replace(tzinfo=timezone.utc)

            diff_days = (exp_dt - now).total_seconds() / 86400.0
            if diff_days < 0:
                # Expired notice
                deadline_boost = -1000.0
            elif diff_days <= 3.0:
                # Imminent deadline (0-3 days remaining)
                deadline_boost = 50.0 + (3.0 - diff_days) * 10.0
            elif diff_days <= 7.0:
                # Approaching deadline (4-7 days remaining)
                deadline_boost = 30.0 + (7.0 - diff_days) * 5.0
            elif diff_days <= 14.0:
                deadline_boost = 10.0
        except Exception:
            deadline_boost = 0.0

    # Recency component: decay over 30 days
    days_old = max(0.0, (now.timestamp() - created_ts) / 86400.0) if created_ts > 0 else 30.0
    recency_score = max(0.0, 100.0 - (days_old * 3.33))

    total_score = round(recency_score + deadline_boost + priority_boost, 2)
    return (total_score, created_ts, item.id)


class ExploreService:
    """Aggregates trending communities, upcoming events, ward-tailored suggestions,

    and official government notices via Person 1's PostService contract.
    """

    def __init__(
        self,
        session: Session,
        post_service: PostServiceProtocol | None = None,
        notice_read_service: NoticeReadServiceProtocol | None = None,
    ) -> None:
        self.session = session
        self.post_service = post_service or get_post_service()
        self.notice_read_service = notice_read_service or get_notice_read_service()

    def get_explore_feed(
        self,
        *,
        viewer: AuthenticatedUser | None = None,
        category: str | None = None,
        province: str | None = None,
        limit: int = 10,
    ) -> ExploreResponse:
        """Fetch unified explore feed with deterministic ranking and caching metadata."""
        now = datetime.now(timezone.utc)

        # ---------------------------------------------------------------------
        # 1. Trending Communities
        # ---------------------------------------------------------------------
        comm_stmt = select(Community).where(Community.access_type != "private")
        if province and province != "all":
            comm_stmt = comm_stmt.where(Community.province == province)
        if category and category != "all":
            comm_stmt = comm_stmt.where(Community.category == category)

        all_comms = list(self.session.scalars(comm_stmt).all())

        # Sort deterministically
        sorted_comms = sorted(
            all_comms,
            key=lambda c: (
                _compute_trending_score(c),
                c.member_count,
                c.created_at.timestamp() if c.created_at else 0.0,
                c.id,
            ),
            reverse=True,
        )

        trending_items = [
            TrendingCommunityItem(
                id=c.id,
                slug=c.slug,
                name=c.name,
                category=c.category,
                member_count=c.member_count,
                posts_per_day=c.posts_per_day,
                trending_score=_compute_trending_score(c),
                location_label=c.location_label,
                province=c.province,
                avatar_url=getattr(c, "avatar_url", c.cover_image_url or None),
                banner_url=getattr(c, "banner_url", None),
            )
            for c in sorted_comms[:limit]
        ]

        # ---------------------------------------------------------------------
        # 2. Upcoming Events
        # ---------------------------------------------------------------------
        event_stmt = select(Event).where(
            Event.status != "cancelled",
            Event.visibility != "private",
            Event.ends_at >= now,
        )
        if province and province != "all":
            event_stmt = event_stmt.where(Event.province == province)
        if category and category != "all":
            event_stmt = event_stmt.where(Event.category == category)

        all_events = list(self.session.scalars(event_stmt).all())
        # Sort deterministically: starts_at ASC -> going_count DESC -> id ASC
        sorted_events = sorted(
            all_events,
            key=lambda e: (
                e.starts_at.timestamp() if e.starts_at else 0.0,
                -e.going_count,
                e.id,
            ),
        )

        upcoming_items = [
            UpcomingEventItem(
                id=e.id,
                slug=e.slug,
                title=e.title,
                category=e.category,
                starts_at=e.starts_at,
                date_iso=e.date_iso,
                start_time=e.start_time,
                location=e.location,
                venue=e.venue,
                location_label=e.location_label,
                going_count=e.going_count,
                capacity=e.capacity,
                cover_image_url=e.cover_image_url,
            )
            for e in sorted_events[:limit]
        ]

        # ---------------------------------------------------------------------
        # 3. Suggested Communities (by viewer ward / province)
        # ---------------------------------------------------------------------
        suggested_items: list[SuggestedCommunityItem] = []
        user_ward = viewer.ward_label if viewer else None
        user_province = viewer.province if viewer else None

        for c in sorted_comms:
            reason = "Recommended for you"
            if user_ward and user_ward.lower() in (c.location_label or "").lower():
                reason = f"Active in {user_ward}"
            elif user_province and user_province.lower() == (c.province or "").lower():
                reason = f"Popular in {user_province}"

            suggested_items.append(
                SuggestedCommunityItem(
                    id=c.id,
                    slug=c.slug,
                    name=c.name,
                    description=c.description[:180],
                    category=c.category,
                    member_count=c.member_count,
                    location_label=c.location_label,
                    match_reason=reason,
                )
            )
            if len(suggested_items) >= limit:
                break

        # ---------------------------------------------------------------------
        # 4. Government Notices (via canonical PostService source filter & P3 NoticeReadService metadata)
        # ---------------------------------------------------------------------
        notices: list[GovernmentNoticeItem] = []
        if self.post_service:
            raw_notices = self.post_service.list_posts_by_source(
                source_type="government_notice",
                source_id="government_notice",
                limit=limit,
                viewer=viewer,
            )
            if not raw_notices:
                # Fallback to search_posts with category='government_notice'
                raw_notices = self.post_service.search_posts(
                    "", category="government_notice", limit=limit
                )

            for p in raw_notices:
                # Strictly prevent any leakage of unpublished drafts or withdrawn notices
                if p.visibility in ("draft", "withdrawn") or getattr(p, "status", None) == "withdrawn":
                    continue

                # Query P3 NoticeReadService for metadata
                meta = (
                    self.notice_read_service.get_notice(p.id)
                    if self.notice_read_service
                    else None
                )
                if meta and (meta.status != "published" or getattr(meta, "is_withdrawn", False)):
                    continue

                notices.append(
                    GovernmentNoticeItem(
                        id=p.id,
                        title=meta.title if meta else f"Notice from {p.author_name}",
                        content=p.content,
                        author_name=meta.issuing_authority if meta else p.author_name,
                        location_label=p.location_label,
                        created_at=p.created_at,
                        media_url=p.media_url,
                        reference_number=meta.reference_number if meta else None,
                        priority=meta.priority if meta else "normal",
                        category=meta.category if meta else (p.category or "announcement"),
                        expiry_date=meta.expiry_date if meta else None,
                        ward_number=meta.ward_number if meta else None,
                        department=meta.department if meta else None,
                    )
                )

            # Sort notices deterministically using recency, deadline proximity, and priority
            notices.sort(key=lambda n: _compute_notice_ranking_score(n, now), reverse=True)
            notices = notices[:limit]

        # ---------------------------------------------------------------------
        # 5. Deterministic ETag and Cache Fingerprint
        # ---------------------------------------------------------------------
        etag_seed = "-".join(
            [c.id for c in trending_items[:3]]
            + [e.id for e in upcoming_items[:3]]
            + [n.id for n in notices[:3]]
        )
        etag = f'"{hashlib.md5(etag_seed.encode("utf-8")).hexdigest()[:16]}"'

        return ExploreResponse(
            trending_communities=trending_items,
            upcoming_events=upcoming_items,
            suggested_communities=suggested_items,
            government_notices=notices,
            last_updated=now,
            etag=etag,
        )
