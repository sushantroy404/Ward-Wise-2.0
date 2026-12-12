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
  - **Response `201 Created`**: `NoticeDocumentUploadResponse`
- `GET /api/v1/notices/{notice_id}/extraction`
  - **Auth**: `require_role(ward_official, municipality_admin, super_admin)`
  - **Response `200 OK`**: `ExtractionResult` (`raw_ocr_text`, `extracted_fields`, `confidence_scores`, `extraction_warnings`, `ai_provider`, `model_version`).
  - **Error Responses**: `401 Unauthorized`, `403 Forbidden` (citizen), `404 Not Found`.
