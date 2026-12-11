from fastapi import APIRouter, Depends, File, UploadFile, status
from backend.app.core.dependencies import get_current_user
from backend.app.core.storage import storage_service
from backend.app.models.user import User
from backend.app.schemas.storage import FileUploadResponse

router = APIRouter()


@router.post("/upload", response_model=FileUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_file(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
):
    """Upload media file (image or pdf) to shared storage."""
    file_info = await storage_service.save_file(file)
    return FileUploadResponse(
        filename=file_info["filename"],
        originalName=file_info["original_name"],
        url=file_info["url"],
        size=file_info["size"],
        contentType=file_info["content_type"],
    )
