import os
import uuid
import shutil
from pathlib import Path
from fastapi import UploadFile
from backend.app.core.config import settings
from backend.app.core.exceptions import BadRequestException


class StorageService:
    def __init__(self, upload_dir: str = settings.UPLOAD_DIR):
        self.upload_dir = Path(upload_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    async def save_file(self, file: UploadFile) -> dict:
        filename = file.filename or "upload"
        ext = Path(filename).suffix.lower()

        allowed_extensions = (
            settings.ALLOWED_IMAGE_EXTENSIONS + settings.ALLOWED_DOCUMENT_EXTENSIONS
        )
        if ext not in allowed_extensions:
            raise BadRequestException(
                f"File type '{ext}' is not permitted. Allowed: {', '.join(allowed_extensions)}"
            )

        # Generate unique storage filename
        unique_name = f"{uuid.uuid4().hex}{ext}"
        destination = self.upload_dir / unique_name

        total_bytes = 0
        try:
            with open(destination, "wb") as buffer:
                while chunk := await file.read(1024 * 64):  # 64KB chunks
                    total_bytes += len(chunk)
                    if total_bytes > settings.MAX_UPLOAD_SIZE_BYTES:
                        raise BadRequestException(
                            f"File size exceeds maximum allowed size ({settings.MAX_UPLOAD_SIZE_BYTES // (1024 * 1024)} MB)"
                        )
                    buffer.write(chunk)
        except Exception:
            if destination.exists():
                destination.unlink(missing_ok=True)
            raise

        url = f"{settings.STATIC_UPLOADS_URL}/{unique_name}"
        return {
            "filename": unique_name,
            "original_name": filename,
            "url": url,
            "size": total_bytes,
            "content_type": file.content_type or "application/octet-stream",
        }


storage_service = StorageService()

