from pydantic import BaseModel, ConfigDict


class FileUploadResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    filename: str
    originalName: str
    url: str
    size: int
    contentType: str
