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

---

## 4. Notice Draft Management Endpoints (Phase 3)

### `GET /api/v1/notices/drafts`
List notice drafts with administrative filtering, ward scoping, and pagination.

- **Auth**: `require_role(ward_official, municipality_admin, super_admin)`
- **Query Parameters**:
  - `status` (string, optional): Filter by draft status. Permitted values: `"drafted"`, `"in_review"`, `"approved"`, `"rejected"`, `"published"`, `"archived"`. Passing an unrecognized status returns `400 Bad Request`.
  - `ward_number` (int, optional): Filter by ward number.
    - *Ward Scoping Rule*: For `ward_official` users with an assigned `ward_number`, queries are automatically restricted to their ward. Attempting to query another ward (`?ward_number=X` where `X != user.ward_number`) returns `403 Forbidden`.
    - `municipality_admin` and `super_admin` may query all wards or specify any `ward_number`.
  - `page` (int, default `1`, min `1`): Current page number.
  - `limit` (int, default `20`, min `1`, max `100`): Results per page.
- **Response `200 OK`** (`NoticeDraftListResponse`):
  ```json
  {
    "items": [
      {
        "id": "string",
        "title_nepali": "string",
        "title_english": "string | null",
        "category": "string",
        "ward_number": 3,
        "issuer": "string",
        "published_date_bs": "2081-05-15 | null",
        "published_date_ad": "2026-08-31T00:00:00Z | null",
        "priority": "normal | low | high | urgent",
        "status": "drafted | in_review | approved | rejected | published",
        "extraction_id": "string | null",
        "created_by_user_id": "string",
        "created_at": "2026-01-01T00:00:00Z",
        "updated_at": "2026-01-01T00:00:00Z"
      }
    ],
    "total": 42,
    "page": 1,
    "limit": 20,
    "pages": 3
  }
  ```
- **Error Responses**:
  - `401 Unauthorized`: Missing or invalid Bearer token.
  - `403 Forbidden`: Citizen role, or cross-ward query violation by ward official.
  - `400 Bad Request`: Invalid status filter.

---

### `GET /api/v1/notices/drafts/{draft_id}`
Retrieve complete draft details including safe document metadata, extraction info, review history, and publication state.

- **Auth**: `require_role(ward_official, municipality_admin, super_admin)`
- **Ward Scoping Rule**: `ward_official` cannot view drafts belonging to a different ward (`403 Forbidden`).
- **Response `200 OK`** (`NoticeDraftDetailResponse`):
  ```json
  {
    "id": "draft-uuid",
    "title_nepali": "वडा ३ को सूचना",
    "title_english": "Ward 3 Notice",
    "category": "health",
    "ward_number": 3,
    "issuer": "Ward 3 Office",
    "published_date_bs": "2081-05-15",
    "published_date_ad": "2026-08-31T00:00:00Z",
    "summary_nepali": "सूचना सारांश...",
    "summary_english": "Notice summary...",
    "priority": "normal",
    "status": "in_review",
    "extraction_id": "ext-uuid",
    "created_by_user_id": "user-uuid",
    "created_at": "2026-01-01T00:00:00Z",
    "updated_at": "2026-01-01T00:00:00Z",
    "document": {
      "id": "doc-uuid",
      "filename": "scan.pdf",
      "mime_type": "application/pdf",
      "file_size_bytes": 1048576,
      "checksum_sha256": "abcdef...",
      "uploaded_at": "2026-01-01T00:00:00Z"
    },
    "extraction": {
      "id": "ext-uuid",
      "document_id": "doc-uuid",
      "ai_provider": "gemini",
      "model_version": "gemini-2.5-flash",
      "raw_ocr_text": "...",
      "extracted_fields": {
        "title": "...",
        "ward": 3
      },
      "confidence_scores": {
        "title": 0.95
      },
      "extraction_warnings": [],
      "created_at": "2026-01-01T00:00:00Z"
    },
    "reviews": [
      {
        "id": "rev-uuid",
        "reviewer_user_id": "reviewer-uuid",
        "decision": "revision_requested",
        "feedback_notes": "Please refine the Nepali title",
        "reviewed_at": "2026-01-01T00:00:00Z"
      }
    ],
    "publication": {
      "is_published": false,
      "published_notice_id": null,
      "canonical_post_id": null,
      "published_at": null
    }
  }
  ```
- **Privacy Guarantee**: Does NOT expose raw storage internal paths or credentials.
- **Error Responses**:
  - `401 Unauthorized`: Missing or invalid Bearer token.
  - `403 Forbidden`: Citizen role, or cross-ward draft access by ward official.
  - `404 Not Found`: Draft ID does not exist.

---

### `PATCH /api/v1/notices/drafts/{draft_id}`
Update draft metadata fields while preserving linked documents and recording changes in the audit log.

- **Auth**: `require_role(ward_official, municipality_admin, super_admin)`
- **Header**: `X-Request-ID` (optional, traced into audit log)
- **Lifecycle Rules**:
  - Permitted editable statuses: `"drafted"`, `"in_review"`, `"rejected"`.
  - Drafts in `"approved"`, `"published"`, or `"archived"` status cannot be edited via PATCH (`400 Bad Request`).
  - **Arbitrary Status Transitions Prohibited**: The `status` field cannot be modified via PATCH (`400 Bad Request`). To transition status, use the dedicated workflow endpoints:
    - `/drafts/{draft_id}/submit-review` (drafted/rejected -> in_review)
    - `/drafts/{draft_id}/decide` (in_review -> approved | rejected)
    - `/publish/{draft_id}` (approved -> published)
- **Ward Scoping Rule**:
  - `ward_official` cannot modify a draft belonging to another ward (`403 Forbidden`).
  - `ward_official` cannot reassign a draft's `ward_number` to a different ward (`403 Forbidden`).
- **Request Body** (`NoticeDraftUpdate`, extra fields forbidden):
  ```json
  {
    "title_nepali": "string (min 3, max 500, optional)",
    "title_english": "string (max 500, optional)",
    "category": "string (max 100, optional)",
    "ward_number": 3,
    "issuer": "string (min 2, max 255, optional)",
    "published_date_bs": "string (max 20, optional)",
    "published_date_ad": "2026-08-31T00:00:00Z (optional)",
    "summary_nepali": "string (optional)",
    "summary_english": "string (optional)",
    "priority": "low | normal | high | urgent (optional)"
  }
  ```
- **Audit Trail**: Every modification creates an immutable `NoticeAuditEvent` recording actor ID, timestamp, and the list of updated fields.
- **Response `200 OK`**: Returns the complete updated `NoticeDraftDetailResponse` object.
- **Error Responses**:
  - `401 Unauthorized`: Missing or invalid Bearer token.
  - `403 Forbidden`: Citizen role, or cross-ward modification attempt.
  - `404 Not Found`: Draft ID does not exist.
  - `422 Unprocessable Entity`: Invalid fields, unknown extra fields, or pattern/length validation failures.
  - `400 Bad Request`: Attempting to edit a published/approved/archived draft, or attempting arbitrary status mutation via PATCH.
