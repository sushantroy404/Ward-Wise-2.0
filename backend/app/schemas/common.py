from typing import Any, Generic, List, Optional, TypeVar
from pydantic import BaseModel, Field

T = TypeVar("T")


# Page & Limit Pagination (Used for admin lists, member rosters, tables)
class PaginationParams(BaseModel):
    page: int = Field(1, ge=1, description="Page number starting at 1")
    page_size: int = Field(20, ge=1, le=100, description="Items per page")


class PaginatedResponse(BaseModel, Generic[T]):
    items: List[T]
    total: int
    page: int
    page_size: int
    has_next: bool


# Cursor Pagination (Used for infinite feeds, event activity streams)
class CursorPaginationParams(BaseModel):
    cursor: Optional[str] = Field(None, description="Opaque cursor token (e.g. ISO timestamp or ID)")
    limit: int = Field(20, ge=1, le=100, description="Items to fetch")


class CursorPaginatedResponse(BaseModel, Generic[T]):
    items: List[T]
    next_cursor: Optional[str] = None
    has_more: bool = False
    limit: int = 20


# Standard Success & Error Response Envelopes
class ResponseEnvelope(BaseModel, Generic[T]):
    data: T
    message: Optional[str] = None
    success: bool = True
    request_id: Optional[str] = None


class ErrorEnvelope(BaseModel):
    detail: Any
    code: str
    request_id: Optional[str] = None


class MessageResponse(BaseModel):
    message: str
    success: bool = True
