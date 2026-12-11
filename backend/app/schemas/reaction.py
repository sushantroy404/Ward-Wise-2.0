from pydantic import BaseModel, ConfigDict


class ReactionToggleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    isLiked: bool
    likeCount: int


class SavedPostToggleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    isSaved: bool
