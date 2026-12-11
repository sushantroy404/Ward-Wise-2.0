"""SQLAlchemy repository for Community, CommunityMembership, CommunityRule, Moderation, and Reports.

Owned by Person 2 (Communities & Engagement).
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.modules.communities.models import (
    Community,
    CommunityAnnouncement,
    CommunityMembership,
    CommunityModerationAction,
    CommunityReport,
    CommunityRule,
)


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "community"


class CommunityRepository:
    """Data-access layer for communities, memberships, rules, and moderation."""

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

    def update_community(self, community: Community) -> Community:
        community.updated_at = datetime.now(timezone.utc)
        self.db.add(community)
        self.db.flush()
        return community

    def archive_community(self, community: Community) -> Community:
        community.is_archived = True
        community.updated_at = datetime.now(timezone.utc)
        self.db.add(community)
        self.db.flush()
        return community

    # -------------------------------------------------------------------------
    # Memberships
    # -------------------------------------------------------------------------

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

    def list_memberships(
        self,
        community_id: str,
        *,
        role: str | None = None,
        status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[CommunityMembership]:
        stmt = select(CommunityMembership).where(CommunityMembership.community_id == community_id)
        if role:
            stmt = stmt.where(CommunityMembership.role == role)
        if status:
            stmt = stmt.where(CommunityMembership.status == status)
        stmt = stmt.order_by(CommunityMembership.joined_at.asc()).offset(offset).limit(limit)
        return list(self.db.scalars(stmt).all())

    def count_active_owners(self, community_id: str) -> int:
        count = self.db.scalar(
            select(func.count(CommunityMembership.id)).where(
                CommunityMembership.community_id == community_id,
                CommunityMembership.role == "owner",
                CommunityMembership.status == "active",
            )
        )
        return int(count or 0)

    # -------------------------------------------------------------------------
    # Rules
    # -------------------------------------------------------------------------

    def add_rule(self, rule: CommunityRule) -> CommunityRule:
        self.db.add(rule)
        self.db.flush()
        return rule

    def get_rule(self, community_id: str, rule_id: str) -> CommunityRule | None:
        return self.db.scalar(
            select(CommunityRule).where(
                CommunityRule.id == rule_id,
                CommunityRule.community_id == community_id,
            )
        )

    def list_rules(self, community_id: str) -> list[CommunityRule]:
        return list(
            self.db.scalars(
                select(CommunityRule)
                .where(CommunityRule.community_id == community_id)
                .order_by(CommunityRule.position.asc())
            ).all()
        )

    def update_rule(self, rule: CommunityRule) -> CommunityRule:
        self.db.add(rule)
        self.db.flush()
        return rule

    def delete_rule(self, community_id: str, rule_id: str) -> bool:
        rule = self.get_rule(community_id, rule_id)
        if rule:
            self.db.delete(rule)
            self.db.flush()
            return True
        return False

    # -------------------------------------------------------------------------
    # Discovery
    # -------------------------------------------------------------------------

    def discover(
        self,
        *,
        viewer_id: str | None = None,
        category: str | None = None,
        province: str | None = None,
        query: str | None = None,
        trending: bool = False,
        ward_label: str | None = None,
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
        if ward_label:
            stmt = stmt.where(Community.location_label.ilike(f"%{ward_label}%"))
        if query and query.strip():
            pattern = f"%{query.strip()}%"
            stmt = stmt.where(
                or_(
                    Community.name.ilike(pattern),
                    Community.description.ilike(pattern),
                    Community.location_label.ilike(pattern),
                )
            )

        if trending:
            stmt = stmt.order_by(Community.posts_per_day.desc(), Community.member_count.desc())
        else:
            stmt = stmt.order_by(Community.member_count.desc())

        return list(self.db.scalars(stmt.offset(offset).limit(limit)).all())

    # -------------------------------------------------------------------------
    # Moderation & Reports
    # -------------------------------------------------------------------------

    def create_report(self, report: CommunityReport) -> CommunityReport:
        self.db.add(report)
        self.db.flush()
        return report

    def list_reports(
        self,
        community_id: str,
        *,
        status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[CommunityReport]:
        stmt = select(CommunityReport).where(CommunityReport.community_id == community_id)
        if status:
            stmt = stmt.where(CommunityReport.status == status)
        stmt = stmt.order_by(CommunityReport.created_at.desc()).offset(offset).limit(limit)
        return list(self.db.scalars(stmt).all())

    def get_report(self, community_id: str, report_id: str) -> CommunityReport | None:
        return self.db.scalar(
            select(CommunityReport).where(
                CommunityReport.id == report_id,
                CommunityReport.community_id == community_id,
            )
        )

    def update_report(self, report: CommunityReport) -> CommunityReport:
        self.db.add(report)
        self.db.flush()
        return report

    def log_moderation_action(self, action: CommunityModerationAction) -> CommunityModerationAction:
        self.db.add(action)
        self.db.flush()
        return action

    def list_moderation_actions(
        self,
        community_id: str,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> list[CommunityModerationAction]:
        stmt = (
            select(CommunityModerationAction)
            .where(CommunityModerationAction.community_id == community_id)
            .order_by(CommunityModerationAction.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(self.db.scalars(stmt).all())
