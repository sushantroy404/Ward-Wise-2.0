"""Community repository for database access."""

import re
from typing import List, Optional, Sequence, Tuple
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from backend.app.modules.communities.models import (
    Community,
    CommunityMemberRole,
    CommunityMembership,
    CommunityMembershipStatus,
    CommunityRule,
    CommunityVisibility,
    CommunityReport,
    CommunityReportStatus,
    CommunityModerationLog,
    CommunityModerationActionType,
)


def slugify(text: str) -> str:
    """Generate a clean URL-friendly slug from text."""
    text = text.strip().lower()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_-]+", "-", text)
    text = re.sub(r"^-+|-+$", "", text)
    return text or "community"


class CommunityRepository:
    """Data access repository for communities, memberships, and rules."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(self, community_id: str, load_rules: bool = False) -> Optional[Community]:
        """Fetch community by its ID."""
        stmt = select(Community).where(Community.id == community_id)
        if load_rules:
            stmt = stmt.options(selectinload(Community.rules))
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_slug(self, slug: str, load_rules: bool = False) -> Optional[Community]:
        """Fetch community by its slug."""
        stmt = select(Community).where(Community.slug == slug)
        if load_rules:
            stmt = stmt.options(selectinload(Community.rules))
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def generate_unique_slug(self, name: str) -> str:
        """Generate a unique slug, appending a suffix if needed."""
        base_slug = slugify(name)
        candidate = base_slug
        count = 1

        while True:
            existing = await self.get_by_slug(candidate)
            if not existing:
                return candidate
            candidate = f"{base_slug}-{count}"
            count += 1

    async def create_community(self, community: Community) -> Community:
        """Add community to session and flush."""
        self.db.add(community)
        await self.db.flush()
        return community

    async def update_community(self, community: Community) -> Community:
        """Update and flush community entity."""
        await self.db.flush()
        return community

    async def list_communities(
        self,
        category: Optional[str] = None,
        ward_number: Optional[int] = None,
        search: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> Sequence[Community]:
        """List communities with optional filtering."""
        stmt = select(Community)
        if category:
            stmt = stmt.where(Community.category == category)
        if ward_number is not None:
            stmt = stmt.where(Community.ward_number == ward_number)
        if search:
            pattern = f"%{search.strip().lower()}%"
            stmt = stmt.where(func.lower(Community.name).like(pattern))

        stmt = stmt.order_by(Community.member_count.desc(), Community.created_at.desc())
        stmt = stmt.limit(limit).offset(offset)
        result = await self.db.execute(stmt)
        return result.scalars().all()

    # --- Membership methods ---

    async def get_membership(self, community_id: str, user_id: str) -> Optional[CommunityMembership]:
        """Get membership record for a specific user in a community."""
        stmt = select(CommunityMembership).where(
            CommunityMembership.community_id == community_id,
            CommunityMembership.user_id == user_id,
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_memberships(
        self,
        community_id: str,
        status: Optional[CommunityMembershipStatus] = None,
        role: Optional[CommunityMemberRole] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Sequence[CommunityMembership]:
        """List memberships for a community with status/role filter."""
        stmt = select(CommunityMembership).where(CommunityMembership.community_id == community_id)
        if status:
            stmt = stmt.where(CommunityMembership.status == status)
        if role:
            stmt = stmt.where(CommunityMembership.role == role)
        stmt = stmt.order_by(CommunityMembership.created_at.asc()).limit(limit).offset(offset)
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def list_user_memberships(
        self,
        user_id: str,
        status: Optional[CommunityMembershipStatus] = CommunityMembershipStatus.ACTIVE,
    ) -> Sequence[CommunityMembership]:
        """Get all memberships for a user."""
        stmt = select(CommunityMembership).where(CommunityMembership.user_id == user_id)
        if status:
            stmt = stmt.where(CommunityMembership.status == status)
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def create_membership(self, membership: CommunityMembership) -> CommunityMembership:
        """Add new membership record."""
        self.db.add(membership)
        await self.db.flush()
        return membership

    async def count_active_owners(self, community_id: str) -> int:
        """Count active owners in a community for last-owner protection."""
        stmt = select(func.count(CommunityMembership.id)).where(
            CommunityMembership.community_id == community_id,
            CommunityMembership.role == CommunityMemberRole.OWNER,
            CommunityMembership.status == CommunityMembershipStatus.ACTIVE,
        )
        result = await self.db.execute(stmt)
        return result.scalar() or 0

    async def update_member_count(self, community_id: str) -> int:
        """Recalculate and update the active member count of a community."""
        stmt = select(func.count(CommunityMembership.id)).where(
            CommunityMembership.community_id == community_id,
            CommunityMembership.status == CommunityMembershipStatus.ACTIVE,
        )
        result = await self.db.execute(stmt)
        active_count = result.scalar() or 0

        await self.db.execute(
            update(Community).where(Community.id == community_id).values(member_count=active_count)
        )
        await self.db.flush()
        return active_count

    # --- Rule methods ---

    async def list_rules(self, community_id: str) -> Sequence[CommunityRule]:
        """List ordered rules for a community."""
        stmt = select(CommunityRule).where(
            CommunityRule.community_id == community_id
        ).order_by(CommunityRule.order_index.asc())
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def add_rule(self, rule: CommunityRule) -> CommunityRule:
        """Add a rule to a community."""
        self.db.add(rule)
        await self.db.flush()
        return rule

    async def get_rule(self, rule_id: str, community_id: str) -> Optional[CommunityRule]:
        """Get a specific rule by id and community_id."""
        stmt = select(CommunityRule).where(
            CommunityRule.id == rule_id,
            CommunityRule.community_id == community_id,
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def delete_rule(self, rule: CommunityRule) -> None:
        """Delete a community rule."""
        await self.db.delete(rule)
        await self.db.flush()

    # --- Moderation and Reports methods ---

    async def create_report(self, report: CommunityReport) -> CommunityReport:
        """Add new community report."""
        self.db.add(report)
        await self.db.flush()
        return report

    async def get_report(self, report_id: str, community_id: str) -> Optional[CommunityReport]:
        """Fetch report by id."""
        stmt = select(CommunityReport).where(
            CommunityReport.id == report_id,
            CommunityReport.community_id == community_id,
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def list_reports(
        self,
        community_id: str,
        status: Optional[CommunityReportStatus] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Sequence[CommunityReport]:
        """List reports in a community moderation queue."""
        stmt = select(CommunityReport).where(CommunityReport.community_id == community_id)
        if status:
            stmt = stmt.where(CommunityReport.status == status)
        stmt = stmt.order_by(CommunityReport.created_at.desc()).limit(limit).offset(offset)
        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def create_moderation_log(self, log: CommunityModerationLog) -> CommunityModerationLog:
        """Record moderation action log."""
        self.db.add(log)
        await self.db.flush()
        return log

    async def list_moderation_logs(
        self,
        community_id: str,
        limit: int = 50,
        offset: int = 0,
    ) -> Sequence[CommunityModerationLog]:
        """List moderation logs for a community."""
        stmt = (
            select(CommunityModerationLog)
            .where(CommunityModerationLog.community_id == community_id)
            .order_by(CommunityModerationLog.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.db.execute(stmt)
        return result.scalars().all()

