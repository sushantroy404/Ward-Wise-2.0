from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class ReactionCreate(BaseModel):
    reaction_type: str = Field("like", max_length=20)


class ReactionToggleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    isLiked: bool
    likeCount: int
    reactionType: str = "like"


class SavedPostToggleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    isSaved: bool
