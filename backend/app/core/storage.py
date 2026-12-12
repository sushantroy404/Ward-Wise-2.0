import os
import uuid
import shutil
from pathlib import Path
from typing import Optional
from fastapi import UploadFile
from backend.app.core.config import settings
from backend.app.core.exceptions import BadRequestException


class StorageService:
    def __init__(self, upload_dir: str = settings.UPLOAD_DIR):
        self.upload_dir = Path(upload_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    async def save_file(self, file: UploadFile, subfolder: Optional[str] = None) -> dict:
        filename = file.filename or "upload"
        ext = Path(filename).suffix.lower()

        allowed_extensions = (
            settings.ALLOWED_IMAGE_EXTENSIONS + settings.ALLOWED_DOCUMENT_EXTENSIONS
        )
        if ext not in allowed_extensions:
            raise BadRequestException(
                f"File type '{ext}' is not permitted. Allowed: {', '.join(allowed_extensions)}"
            )

        target_dir = self.upload_dir
        if subfolder:
            target_dir = target_dir / subfolder
            target_dir.mkdir(parents=True, exist_ok=True)

        # Generate unique storage filename
        unique_name = f"{uuid.uuid4().hex}{ext}"
        destination = target_dir / unique_name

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

        rel_path = f"{subfolder}/{unique_name}" if subfolder else unique_name
        url = f"{settings.STATIC_UPLOADS_URL}/{rel_path}"
        return {
            "filename": unique_name,
            "original_name": filename,
            "url": url,
            "path": rel_path,
            "key": rel_path,
            "size": total_bytes,
            "content_type": file.content_type or "application/octet-stream",
            "subfolder": subfolder,
        }

    async def get_file_bytes(self, filename: str, subfolder: Optional[str] = None) -> bytes:
        target_dir = self.upload_dir / subfolder if subfolder else self.upload_dir
        target_file = target_dir / filename
        if not target_file.exists():
            raise BadRequestException(f"File '{filename}' not found in storage")
        return target_file.read_bytes()


storage_service = StorageService()

