from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field
from backend.app.models.base import BaseModel as DBBaseModel
from backend.app.models.post import Post


class ReportPostRequest(BaseModel):
    reason: str = Field(..., min_length=3, max_length=500, description="Reason for reporting post")
    details: Optional[str] = Field(None, max_length=2000)


class ReportPostResponse(BaseModel):
    post_id: str
    reported: bool = True
    moderation_status: str
    message: str = "Report submitted for moderation review"
