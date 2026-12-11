from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class CommentAuthorSummary(BaseModel):
    id: str
    name: str
    avatarUrl: Optional[str] = None

    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class CommentCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=2000)
    parent_id: Optional[str] = None


class CommentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    postId: str
    author: CommentAuthorSummary
    content: str
    parentId: Optional[str] = None
    depth: int = 0
    isDeleted: bool = False
    createdAt: datetime
    createdAtLabel: str
    replies: Optional[List["CommentResponse"]] = None
