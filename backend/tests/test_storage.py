import io
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_file_upload_success_and_validation(client: AsyncClient, citizen_headers: dict):
    # 1. Valid image upload
    file_content = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15c4"
    files = {"file": ("test_image.png", io.BytesIO(file_content), "image/png")}

    res = await client.post("/api/v1/storage/upload", files=files, headers=citizen_headers)
    assert res.status_code == 201
    data = res.json()
    assert data["originalName"] == "test_image.png"
    assert data["url"].startswith("/uploads/")
    assert data["size"] == len(file_content)

    # 2. Reject forbidden file extension (.exe)
    bad_files = {"file": ("malicious.exe", io.BytesIO(b"executable data"), "application/x-msdownload")}
    bad_res = await client.post("/api/v1/storage/upload", files=bad_files, headers=citizen_headers)
    assert bad_res.status_code == 400
    assert "not permitted" in bad_res.json()["detail"]
