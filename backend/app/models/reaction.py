from typing import Optional
from sqlalchemy import CheckConstraint, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.models.base import BaseModel


class Reaction(BaseModel):
    __tablename__ = "reactions"
    __table_args__ = (
        UniqueConstraint("user_id", "post_id", "reaction_type", name="uq_reactions_user_post_type"),
        UniqueConstraint("user_id", "comment_id", "reaction_type", name="uq_reactions_user_comment_type"),
        CheckConstraint(
            "(post_id IS NOT NULL AND comment_id IS NULL) OR (post_id IS NULL AND comment_id IS NOT NULL)",
            name="ck_reactions_single_target",
        ),
    )

    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    post_id: Mapped[Optional[str]] = mapped_column(
        String(36),
        ForeignKey("posts.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    comment_id: Mapped[Optional[str]] = mapped_column(
        String(36),
        ForeignKey("comments.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    reaction_type: Mapped[str] = mapped_column(String(20), default="like", nullable=False)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="reactions")
    post: Mapped[Optional["Post"]] = relationship("Post", back_populates="reactions")
