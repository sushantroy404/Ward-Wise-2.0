import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.core.permissions import PlatformRole


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    phone: str | None = None
    display_name: str
    ward: str | None = None
    municipality: str | None = None
    language_preference: Literal["en", "ne"]
    avatar_url: str | None = None
    status: Literal["active", "suspended"]
    role: str
    email_verified: bool
    phone_verified: bool
    created_at: datetime
    updated_at: datetime


class UserUpdateMe(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=120)
    ward: str | None = Field(default=None, max_length=64)
    municipality: str | None = Field(default=None, max_length=120)
    language_preference: Literal["en", "ne"] | None = None
    avatar_url: str | None = Field(default=None, max_length=512)


class UserStatusUpdate(BaseModel):
    status: Literal["active", "suspended"]


class UserRoleUpdate(BaseModel):
    role: PlatformRole
