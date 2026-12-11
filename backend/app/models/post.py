import enum
from typing import List, Optional
from sqlalchemy import Boolean, Enum, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.models.base import BaseModel, SoftDeleteMixin


class PostType(str, enum.Enum):
    TEXT = "text"
    MEDIA = "media"
    NOTICE = "notice"
    EVENT_SHARE = "event_share"


class PostSourceType(str, enum.Enum):
    GLOBAL = "global"
    COMMUNITY = "community"
    GOVERNMENT_NOTICE = "government_notice"
    EVENT = "event"


class PostVisibility(str, enum.Enum):
    PUBLIC = "public"
    WARD = "ward"
    COMMUNITY = "community"


class PostScope(str, enum.Enum):
    NATIONAL = "national"
    LOCAL = "local"
    WARD = "ward"
    COMMUNITY = "community"


class PostStatus(str, enum.Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    REMOVED = "removed"


class Post(BaseModel, SoftDeleteMixin):
    __tablename__ = "posts"

    # author_id is nullable for system/government posts
    author_id: Mapped[Optional[str]] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    type: Mapped[PostType] = mapped_column(
        Enum(PostType, name="post_type", native_enum=False),
        default=PostType.TEXT,
        nullable=False,
    )

    body: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(String(10), default="ne", nullable=False)

    source_type: Mapped[PostSourceType] = mapped_column(
        Enum(PostSourceType, name="post_source_type", native_enum=False),
        default=PostSourceType.GLOBAL,
        nullable=False,
        index=True,
    )
    source_id: Mapped[Optional[str]] = mapped_column(
        String(36),
        nullable=True,
        index=True,
    )

    # Optional Community Reference (convenience & backwards compatibility)
    community_id: Mapped[Optional[str]] = mapped_column(
        String(36),
        nullable=True,
        index=True,
    )

    visibility: Mapped[PostVisibility] = mapped_column(
        Enum(PostVisibility, name="post_visibility", native_enum=False),
        default=PostVisibility.PUBLIC,
        nullable=False,
    )

    scope: Mapped[PostScope] = mapped_column(
        Enum(PostScope, name="post_scope", native_enum=False),
        default=PostScope.NATIONAL,
        nullable=False,
    )

    status: Mapped[PostStatus] = mapped_column(
        Enum(PostStatus, name="post_status", native_enum=False),
        default=PostStatus.PUBLISHED,
        nullable=False,
        index=True,
    )

    moderation_flags: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
        default=dict,
    )

    media_attachments: Mapped[Optional[list]] = mapped_column(
        JSON,
        nullable=True,
        default=list,
    )

    location_label: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    ward_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    municipality: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)

    # Media slots (backwards compatibility with existing frontend schema)
    media_type: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    media_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    media_alt: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    media_variant: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    media_category_label: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    media_headline: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    media_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Engagement counters
    like_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    comment_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    share_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Gemini AI integration slot (Person 3)
    gemini_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Backward compatibility alias property for content
    @property
    def content(self) -> str:
        return self.body

    @content.setter
    def content(self, val: str) -> None:
        self.body = val

    # Relationships
    author: Mapped[Optional["User"]] = relationship("User", back_populates="posts")
    comments: Mapped[List["Comment"]] = relationship(
        "Comment",
        back_populates="post",
        cascade="all, delete-orphan",
        order_by="Comment.created_at.desc()",
    )
    reactions: Mapped[List["Reaction"]] = relationship(
        "Reaction",
        back_populates="post",
        cascade="all, delete-orphan",
    )
    saved_by_users: Mapped[List["SavedPost"]] = relationship(
        "SavedPost",
        back_populates="post",
        cascade="all, delete-orphan",
    )
