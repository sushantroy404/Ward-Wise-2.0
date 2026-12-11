import enum
from typing import List, Optional
from sqlalchemy import Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.models.base import BaseModel


class PostVisibility(str, enum.Enum):
    PUBLIC = "public"
    WARD = "ward"
    COMMUNITY = "community"


class PostScope(str, enum.Enum):
    NATIONAL = "national"
    LOCAL = "local"
    WARD = "ward"
    COMMUNITY = "community"


class Post(BaseModel):
    __tablename__ = "posts"

    author_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Optional Community Reference (Person 2 Integration)
    community_id: Mapped[Optional[str]] = mapped_column(
        String(36),
        nullable=True,
        index=True,
    )

    content: Mapped[str] = mapped_column(Text, nullable=False)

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

    location_label: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    ward_number: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    municipality: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)

    # Media slots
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

    # Relationships
    author: Mapped["User"] = relationship("User", back_populates="posts")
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
