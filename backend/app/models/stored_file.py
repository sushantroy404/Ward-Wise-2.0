"""StoredFile ORM model for tracking uploaded files and retention."""

from datetime import datetime
from enum import Enum
from typing import Optional
from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.models.base import BaseModel


class StoredFileStatus(str, Enum):
    ACTIVE = "active"
    ORPHANED = "orphaned"
    DELETED = "deleted"


class StoredFile(BaseModel):
    __tablename__ = "stored_files"

    owner_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    purpose: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    key: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    size: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    content_type: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[StoredFileStatus] = mapped_column(
        SAEnum(StoredFileStatus, name="stored_file_status", native_enum=False),
        default=StoredFileStatus.ACTIVE,
        nullable=False,
        index=True,
    )
    deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
