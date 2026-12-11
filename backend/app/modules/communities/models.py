"""SQLAlchemy domain models for Communities, Memberships, Rules, Announcements, and Moderation.

Owned by Person 2 (Communities & Engagement).
Note: Do NOT register centrally in Person 1's Base registry yet.
"""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

# TODO(contract: db_base v1): Replace with `from app.db.base import Base` once P1 lands it.
from app.services.p2_contracts import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid4())


class Community(Base):
    """Civic or local community within WardWise."""

    __tablename__ = "communities"
    __table_args__ = {"extend_existing": True}

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    category: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    cover_image_url: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    location_label: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    province: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    access_type: Mapped[str] = mapped_column(String(24), nullable=False, default="public")
    member_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    posts_per_day: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    # TODO(contract: users_table v1): Attach ForeignKey("users.id") in P1 Alembic migration.
    created_by_user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )

    @property
    def visibility(self) -> str:
        return self.access_type

    @visibility.setter
    def visibility(self, val: str) -> None:
        self.access_type = val

    memberships: Mapped[list[CommunityMembership]] = relationship(
        back_populates="community", cascade="all, delete-orphan"
    )
    rules: Mapped[list[CommunityRule]] = relationship(
        back_populates="community", cascade="all, delete-orphan", order_by="CommunityRule.position"
    )
    announcements: Mapped[list[CommunityAnnouncement]] = relationship(
        back_populates="community", cascade="all, delete-orphan"
    )
    moderation_actions: Mapped[list[CommunityModerationAction]] = relationship(
        back_populates="community", cascade="all, delete-orphan"
    )
    reports: Mapped[list[CommunityReport]] = relationship(
        back_populates="community", cascade="all, delete-orphan"
    )


class CommunityMembership(Base):
    """User membership, role (owner/admin/moderator/member), and status within a Community."""

    __tablename__ = "community_memberships"
    __table_args__ = (
        UniqueConstraint("community_id", "user_id", name="uq_community_membership_user"),
        {"extend_existing": True},
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    community_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("communities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # TODO(contract: users_table v1): Attach ForeignKey("users.id") in P1 Alembic migration.
    user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    user_name: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    user_avatar_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    role: Mapped[str] = mapped_column(String(24), nullable=False, default="member")
    role_label: Mapped[str | None] = mapped_column(String(80), nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="joined", index=True)
    location_label: Mapped[str | None] = mapped_column(String(160), nullable=True)
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )

    community: Mapped[Community] = relationship(back_populates="memberships")


class CommunityRule(Base):
    """Ordered community guidelines/rules."""

    __tablename__ = "community_rules"
    __table_args__ = {"extend_existing": True}

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    community_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("communities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    title: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    description: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    community: Mapped[Community] = relationship(back_populates="rules")


class CommunityAnnouncement(Base):
    """Official or pinned announcements inside a community."""

    __tablename__ = "community_announcements"
    __table_args__ = {"extend_existing": True}

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    community_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("communities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    author_user_id: Mapped[str] = mapped_column(String(64), nullable=False)
    author_name: Mapped[str] = mapped_column(String(160), nullable=False)
    author_role: Mapped[str | None] = mapped_column(String(80), nullable=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    is_pinned: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )

    community: Mapped[Community] = relationship(back_populates="announcements")


class CommunityModerationAction(Base):
    """Audit log of moderation actions taken by community owners/admins/moderators."""

    __tablename__ = "community_moderation_actions"
    __table_args__ = {"extend_existing": True}

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    community_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("communities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    actor_user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    target_type: Mapped[str] = mapped_column(String(32), nullable=False)
    target_id: Mapped[str] = mapped_column(String(64), nullable=False)
    action: Mapped[str] = mapped_column(String(40), nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    community: Mapped[Community] = relationship(back_populates="moderation_actions")


class CommunityReport(Base):
    """User-submitted moderation report within a community."""

    __tablename__ = "community_reports"
    __table_args__ = {"extend_existing": True}

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    community_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("communities.id", ondelete="CASCADE"), nullable=False, index=True
    )
    reporter_user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    target_type: Mapped[str] = mapped_column(String(32), nullable=False)
    target_id: Mapped[str] = mapped_column(String(64), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="open", index=True)
    resolved_by_user_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    resolution_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    community: Mapped[Community] = relationship(back_populates="reports")
