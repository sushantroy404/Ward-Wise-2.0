"""Community domain models and enums.

Follows architectural conventions:
- Inherits from BaseModel (which provides UUID id, created_at, updated_at).
- Does not edit backend.app.models.base or registry.
- Unregistered in registry (handled via migration proposal for P1 to land).
"""

from datetime import datetime, timezone
from enum import Enum
from typing import List, Optional
from sqlalchemy import (
    Boolean,
    DateTime,
    Enum as SAEnum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.models.base import BaseModel


class CommunityVisibility(str, Enum):
    """Visibility / access type for communities."""
    PUBLIC = "public"
    PRIVATE = "private"
    RESTRICTED = "restricted"


class CommunityMemberRole(str, Enum):
    """Roles within a community."""
    OWNER = "owner"
    ADMIN = "admin"
    MODERATOR = "moderator"
    MEMBER = "member"


class CommunityMembershipStatus(str, Enum):
    """Membership statuses."""
    PENDING = "pending"
    ACTIVE = "active"
    BANNED = "banned"
    LEFT = "left"


class CommunityReportStatus(str, Enum):
    """Status for community report/moderation queue."""
    PENDING = "pending"
    RESOLVED = "resolved"
    DISMISSED = "dismissed"


class CommunityModerationActionType(str, Enum):
    """Actions performed in community moderation."""
    REMOVE_POST = "remove_post"
    BAN_USER = "ban_user"
    UNBAN_USER = "unban_user"
    WARN_USER = "warn_user"
    DISMISS_REPORT = "dismiss_report"


class CommunityCategory(str, Enum):
    """Categories aligned with frontend interfaces."""
    CIVIC = "civic"
    LOCAL = "local"
    EDUCATION = "education"
    TECHNOLOGY = "technology"
    CULTURE = "culture"
    ENVIRONMENT = "environment"


class Community(BaseModel):
    """Community entity."""
    __tablename__ = "communities"

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[CommunityCategory] = mapped_column(
        SAEnum(CommunityCategory, name="community_category", native_enum=False),
        default=CommunityCategory.CIVIC,
        nullable=False,
        index=True,
    )
    visibility: Mapped[CommunityVisibility] = mapped_column(
        SAEnum(CommunityVisibility, name="community_visibility", native_enum=False),
        default=CommunityVisibility.PUBLIC,
        nullable=False,
        index=True,
    )
    province: Mapped[str] = mapped_column(String(100), default="Bagmati Province", nullable=False)
    location_label: Mapped[str] = mapped_column(String(150), default="Dhulikhel, Ward 4", nullable=False)
    ward_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    cover_image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    member_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    creator_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)

    # Relationships
    memberships: Mapped[List["CommunityMembership"]] = relationship(
        "CommunityMembership", back_populates="community", cascade="all, delete-orphan"
    )
    rules: Mapped[List["CommunityRule"]] = relationship(
        "CommunityRule", back_populates="community", cascade="all, delete-orphan", order_by="CommunityRule.order_index"
    )
    reports: Mapped[List["CommunityReport"]] = relationship(
        "CommunityReport", back_populates="community", cascade="all, delete-orphan"
    )
    moderation_logs: Mapped[List["CommunityModerationLog"]] = relationship(
        "CommunityModerationLog", back_populates="community", cascade="all, delete-orphan"
    )


class CommunityMembership(BaseModel):
    """Community membership entity."""
    __tablename__ = "community_memberships"
    __table_args__ = (
        UniqueConstraint("community_id", "user_id", name="uq_community_memberships_community_user"),
    )

    community_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("communities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[CommunityMemberRole] = mapped_column(
        SAEnum(CommunityMemberRole, name="community_member_role", native_enum=False),
        default=CommunityMemberRole.MEMBER,
        nullable=False,
    )
    status: Mapped[CommunityMembershipStatus] = mapped_column(
        SAEnum(CommunityMembershipStatus, name="community_membership_status", native_enum=False),
        default=CommunityMembershipStatus.ACTIVE,
        nullable=False,
        index=True,
    )
    banned_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    banned_reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    banned_by_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    approved_by_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    community: Mapped["Community"] = relationship("Community", back_populates="memberships")


class CommunityRule(BaseModel):
    """Community guideline / rule entity."""
    __tablename__ = "community_rules"

    community_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("communities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Relationships
    community: Mapped["Community"] = relationship("Community", back_populates="rules")


class CommunityReport(BaseModel):
    """Reports submitted by members for community moderation."""
    __tablename__ = "community_reports"

    community_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("communities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    reporter_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    target_type: Mapped[str] = mapped_column(String(50), default="post", nullable=False)  # post, member, comment
    target_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    reason: Mapped[str] = mapped_column(String(100), nullable=False)
    details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[CommunityReportStatus] = mapped_column(
        SAEnum(CommunityReportStatus, name="community_report_status", native_enum=False),
        default=CommunityReportStatus.PENDING,
        nullable=False,
        index=True,
    )
    resolved_by_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    resolution_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    community: Mapped["Community"] = relationship("Community", back_populates="reports")


class CommunityModerationLog(BaseModel):
    """Audit log of moderation actions taken in a community."""
    __tablename__ = "community_moderation_logs"

    community_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("communities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    actor_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    action: Mapped[CommunityModerationActionType] = mapped_column(
        SAEnum(CommunityModerationActionType, name="community_moderation_action_type", native_enum=False),
        nullable=False,
        index=True,
    )
    target_type: Mapped[str] = mapped_column(String(50), nullable=False)  # post, member, comment
    target_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    reason: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Relationships
    community: Mapped["Community"] = relationship("Community", back_populates="moderation_logs")
