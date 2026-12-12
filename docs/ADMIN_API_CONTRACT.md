# WardWise 2.0 — Admin & Notices API Contract

This document is the backend source of truth for Person 1 (Frontend Authentication & Admin Portal).

## 1. Authentication & Current User

### `POST /api/v1/auth/login`
- **Auth**: Public
- **Request Body** (`UserLogin`):
  ```json
  {
    "email_or_username": "string",
    "password": "string"
  }
  ```
- **Response `200 OK`** (`Token`):
  ```json
  {
    "access_token": "jwt-string",
    "token_type": "bearer",
    "user": {
      "id": "string",
      "email": "user@example.com",
      "username": "string",
      "full_name": "string",
      "role": "citizen | ward_official | municipality_admin | super_admin",
      "is_active": true,
      "is_verified": false,
      "created_at": "2026-01-01T00:00:00Z",
      "updated_at": "2026-01-01T00:00:00Z"
    }
  }
  ```
- **Error Responses**: `401 Unauthorized` (invalid credentials), `422 Unprocessable Entity` (validation error).

### `GET /api/v1/auth/me`
- **Auth**: `Authorization: Bearer <access_token>`
- **Response `200 OK`**: `UserResponse`
- **Error Responses**: `401 Unauthorized` (missing, expired, or invalid token).

## 2. Authorized Administrative Roles

Administrative endpoints require one of:
- `ward_official`
- `municipality_admin`
- `super_admin`

`citizen` and unauthenticated requests are rejected with `403 Forbidden` or `401 Unauthorized`.

## 3. Government Notices Endpoints (`/api/v1/notices`)

### Public Endpoints
- `GET /api/v1/notices`
  - **Auth**: Public
  - **Query Parameters**: `ward_number` (int, optional), `authority` (string, optional), `limit` (int, default 20), `offset` (int, default 0).
  - **Behavior**: Always returns **only** `status == "published"` and `is_deleted == false` notices. Any non-published `status` query parameter is ignored.
- `GET /api/v1/notices/{notice_id}`
  - **Auth**: Public
  - **Response `200 OK`**: Notice detail object.
  - **Error Responses**: `404 Not Found`.

### Administrative Endpoints
- `POST /api/v1/notices/upload-document`
  - **Auth**: `require_role(ward_official, municipality_admin, super_admin)`
  - **Request**: Multipart file (`file`: `.pdf`, `.png`, `.jpg`)
  - **Behavior**: Uploads and validates document to secure storage (`purpose="notice_document"`). Automatically submits OCR job (`notice.process_document`, version 1) to persistent database-backed `JobQueue` with idempotency key `ocr-{document_id}-v1`.
  - **Response `201 Created`**: `NoticeDocumentUploadResponse` (`document_id`, `filename`, `storage_path`, `mime_type`, `file_size_bytes`, `checksum_sha256`, `uploaded_at`).
- `POST /api/v1/notices/{document_id}/process-ocr`
  - **Auth**: `require_role(ward_official, municipality_admin, super_admin)`
  - **Behavior**: Triggers asynchronous OCR extraction via persistent `JobQueue` (idempotent for version 1).
  - **Response `202 Accepted`**: `NoticeExtractionStartResponse` (`job_id`, `document_id`, `status: "processing"`).
- `POST /api/v1/notices/{notice_id}/reprocess`
  - **Auth**: Authorized officials (`require_role(...)` or `notice_document_auth_check`)
  - **Behavior**: Re-enqueues OCR extraction for a new version (version 2) on the same persistent `JobQueue` without mutating or overwriting the original document or version 1 extraction.
  - **Response `200 OK`**: `{"status": "queued", "job_id": "...", "notice_id": "..."}`.
- `GET /api/v1/notices/{notice_id}/extraction`
  - **Auth**: `require_role(ward_official, municipality_admin, super_admin)`
  - **Response `200 OK`**: `ExtractionResult` (`raw_ocr_text`, `extracted_fields`, `confidence_scores`, `extraction_warnings`, `ai_provider`, `model_version`).
  - **Error Responses**: `401 Unauthorized`, `403 Forbidden` (citizen), `404 Not Found`.
