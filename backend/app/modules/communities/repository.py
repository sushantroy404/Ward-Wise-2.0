"""SQLAlchemy repository for Community, CommunityMembership, and CommunityRule.

Owned by Person 2 (Communities & Engagement).
"""

from __future__ import annotations

import re
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.modules.communities.models import (
    Community,
    CommunityMembership,
    CommunityRule,
)


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "community"


class CommunityRepository:
    """Data-access layer for communities, memberships, and rules."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def unique_slug(self, name: str) -> str:
        base = _slugify(name)
        candidate = base
        suffix = 2
        while self.db.scalar(select(Community.id).where(Community.slug == candidate)) is not None:
            candidate = f"{base}-{suffix}"
            suffix += 1
        return candidate

    def get_by_id_or_slug(self, slug_or_id: str) -> Community | None:
        return self.db.scalar(
            select(Community).where(
                or_(Community.id == slug_or_id, Community.slug == slug_or_id),
                Community.is_archived.is_(False),
            )
        )

    def create_community(self, community: Community) -> Community:
        self.db.add(community)
        self.db.flush()
        return community

    def get_membership(self, community_id: str, user_id: str) -> CommunityMembership | None:
        return self.db.scalar(
            select(CommunityMembership).where(
                CommunityMembership.community_id == community_id,
                CommunityMembership.user_id == user_id,
            )
        )

    def save_membership(self, membership: CommunityMembership) -> CommunityMembership:
        self.db.add(membership)
        self.db.flush()
        return membership

    def count_active_owners(self, community_id: str) -> int:
        count = self.db.scalar(
            select(func.count(CommunityMembership.id)).where(
                CommunityMembership.community_id == community_id,
                CommunityMembership.role == "owner",
                CommunityMembership.status == "active",
            )
        )
        return int(count or 0)

    def add_rule(self, rule: CommunityRule) -> CommunityRule:
        self.db.add(rule)
        self.db.flush()
        return rule

    def list_rules(self, community_id: str) -> list[CommunityRule]:
        return list(
            self.db.scalars(
                select(CommunityRule)
                .where(CommunityRule.community_id == community_id)
                .order_by(CommunityRule.position.asc())
            ).all()
        )

    def discover(
        self,
        *,
        viewer_id: str | None = None,
        category: str | None = None,
        province: str | None = None,
        query: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Community]:
        """Return communities visible to viewer (public/restricted, plus joined private)."""
        stmt = select(Community).where(Community.is_archived.is_(False))
        if viewer_id:
            active_private_ids = select(CommunityMembership.community_id).where(
                CommunityMembership.user_id == viewer_id,
                CommunityMembership.status == "active",
            )
            stmt = stmt.where(
                or_(
                    Community.access_type.in_(("public", "restricted")),
                    Community.id.in_(active_private_ids),
                )
            )
        else:
            stmt = stmt.where(Community.access_type.in_(("public", "restricted")))

        if category and category != "all":
            stmt = stmt.where(Community.category == category)
        if province and province != "all":
            stmt = stmt.where(Community.province == province)
        if query and query.strip():
            pattern = f"%{query.strip()}%"
            stmt = stmt.where(
                or_(
                    Community.name.ilike(pattern),
                    Community.description.ilike(pattern),
                    Community.location_label.ilike(pattern),
                )
            )
        return list(
            self.db.scalars(
                stmt.order_by(Community.member_count.desc()).offset(offset).limit(limit)
            ).all()
        )
