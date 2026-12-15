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
  - **Response `200 OK`** (`List[GovernmentNoticeResponse]`):
    ```json
    [
      {
        "id": "notice-uuid",
        "title_nepali": "खानेपानी आपूर्ति सम्बन्धी सूचना",
        "title_english": "Water Supply Notice",
        "category": "infrastructure",
        "ward_number": 3,
        "issuer": "Ward 3 Office",
        "published_date_bs": "2081-05-15",
        "published_date_ad": "2026-08-31T00:00:00Z",
        "summary_nepali": "सूचना सारांश...",
        "summary_english": "Notice summary...",
        "priority": "normal",
        "status": "published",
        "original_document_id": "doc-uuid",
        "published_by_user_id": "user-uuid",
        "published_at": "2026-08-31T10:00:00Z",
        "canonical_post_id": "post-uuid",
        "created_at": "2026-08-31T09:00:00Z",
        "updated_at": "2026-08-31T10:00:00Z"
      }
    ]
    ```
- `GET /api/v1/notices/{notice_id}`
  - **Auth**: Public
  - **Response `200 OK`** (`GovernmentNoticeResponse`): Complete notice representation matching schema above.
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

---

## 5. Submit for Review (`POST /api/v1/notices/drafts/{draft_id}/submit-review`)

Submit a staged draft for editorial review.

- **Auth**: `require_role(ward_official, municipality_admin, super_admin)`
- **Header**: `X-Request-ID` (optional, traced into audit log)
- **Lifecycle Transition**: Transitions draft status from `"drafted"` or `"rejected"` to `"in_review"`.
- **Validation**:
  - Drafts in `"approved"`, `"published"`, or `"archived"` status cannot be submitted for review (`400 Bad Request`).
  - Draft must belong to the caller's ward if the caller is a `ward_official` (`403 Forbidden`).
- **Audit & Domain Events**:
  - Records an immutable `NoticeAuditEvent` with `from_status="drafted"`, `to_status="in_review"`.
  - Emits domain event `notice.submitted_for_review`.
- **Response `200 OK`**:
  ```json
  {
    "id": "draft-uuid",
    "status": "in_review"
  }
  ```
- **Error Responses**:
  - `401 Unauthorized`: Missing or invalid Bearer token.
  - `403 Forbidden`: Citizen role, or cross-ward draft submission by ward official.
  - `404 Not Found`: Draft ID does not exist.
  - `400 Bad Request`: Invalid lifecycle transition.

---

## 6. Editorial Review Decision (`POST /api/v1/notices/drafts/{draft_id}/decide`)

Submit an editorial decision (approval or rejection) on a notice draft in review.

- **Auth**: `require_role(ward_official, municipality_admin, super_admin)`
- **Header**: `X-Request-ID` (optional, traced into audit log)
- **Separation of Duties (SoD)**:
  - When separation of duties is enabled, the administrator who created the draft CANNOT approve their own draft (`403 Forbidden: Separation of duties violation: Creator cannot approve own draft`).
  - Another authorized official or municipality admin must review and approve the draft.
- **Request Body** (`NoticeReviewRequest`):
  ```json
  {
    "decision": "approved | rejected | revision_requested",
    "feedback_notes": "string (optional)"
  }
  ```
- **Lifecycle Transitions**:
  - `"approved"`: Transitions draft status from `"in_review"` to `"approved"`.
  - `"rejected"`: Transitions draft status from `"in_review"` to `"rejected"`.
- **Audit & Domain Events**:
  - Creates a `ReviewDecision` record linked to the draft.
  - Records an immutable `NoticeAuditEvent` with the decision notes and actor.
  - Emits domain event `notice.approved` or `notice.rejected`.
- **Response `200 OK`** (`NoticeReviewResponse`):
  ```json
  {
    "id": "review-uuid",
    "draft_id": "draft-uuid",
    "reviewer_user_id": "reviewer-user-uuid",
    "decision": "approved | rejected | revision_requested",
    "feedback_notes": "All details verified and approved | null",
    "reviewed_at": "2026-08-31T10:00:00Z"
  }
  ```
- **Error Responses**:
  - `401 Unauthorized`: Missing or invalid Bearer token.
  - `403 Forbidden`: Citizen role, cross-ward access, or separation-of-duties self-approval violation.
  - `404 Not Found`: Draft ID does not exist.
  - `400 Bad Request`: Draft is not in `"in_review"` status.
  - `422 Unprocessable Entity`: Invalid request payload.

---

## 7. Notice Publication (`POST /api/v1/notices/publish/{draft_id}`)

Publish an approved notice draft to the authoritative government notices register and synchronize with the citizen community feed.

- **Auth**: `require_role(ward_official, municipality_admin, super_admin)`
- **Header**: `X-Request-ID` (optional, traced into audit log)
- **Prerequisites**: The notice draft must be in `"approved"` status (`400 Bad Request` if not approved).
- **Core Operations**:
  1. Creates authoritative `GovernmentNotice` entry with `status="published"`.
  2. Updates `NoticeDraft` status to `"published"`.
  3. Creates canonical `Post` in citizen feed (`posts` table) scoped to notice's `ward_number`.
  4. Records `PublicationRecord` recording citizen notification channels dispatched (`feed`, `push`, `sms`).
  5. Records `NoticeAuditEvent` (`from_status="approved"`, `to_status="published"`).
  6. Emits `notice.published` domain event.
- **Idempotency Guarantee**: If a draft is already published, subsequent calls return the existing `GovernmentNoticeResponse` with `201 Created` without generating duplicate notices or feed posts.
- **Response `201 Created`** (`GovernmentNoticeResponse`):
  ```json
  {
    "id": "draft-uuid",
    "title_nepali": "खानेपानी आपूर्ति सम्बन्धी जरूरी सूचना",
    "title_english": "Urgent Notice Regarding Water Supply",
    "category": "infrastructure",
    "ward_number": 3,
    "issuer": "Ward 3 Office",
    "published_date_bs": "2081-05-15",
    "published_date_ad": "2026-08-31T00:00:00Z",
    "summary_nepali": "वडा नं ३ मा खानेपानी पाइपलाइन...",
    "summary_english": "Due to pipeline maintenance...",
    "priority": "urgent",
    "status": "published",
    "original_document_id": "doc-uuid",
    "published_by_user_id": "publisher-user-uuid",
    "published_at": "2026-08-31T10:15:00Z",
    "canonical_post_id": "post-uuid",
    "created_at": "2026-08-31T09:00:00Z",
    "updated_at": "2026-08-31T10:15:00Z"
  }
  ```
- **Error Responses**:
  - `401 Unauthorized`: Missing or invalid Bearer token.
  - `403 Forbidden`: Citizen role, or cross-ward publication attempt by ward official.
  - `404 Not Found`: Draft ID does not exist.
  - `400 Bad Request`: Draft is not in `"approved"` status.

---

## 8. Audit Trail Query (`GET /api/v1/notices/{notice_id}/audit-trail`)

Retrieve the complete, chronological audit history for a notice, draft, or document.

- **Auth**: `require_role(ward_official, municipality_admin, super_admin)`
- **Behavior**:
  - Traverses and resolves related identifiers: querying by `notice_id` (whether draft ID, published notice ID, or original document ID) automatically links and retrieves all associated lifecycle transitions (document upload, OCR extraction, draft updates, review submission, review decisions, publication, and archival).
  - Returns records ordered chronologically by `timestamp ASC`.
- **Response `200 OK`** (`List[NoticeAuditEventResponse]`):
  ```json
  [
    {
      "id": "audit-uuid-1",
      "notice_id": "doc-uuid",
      "actor_id": "user-uuid",
      "from_status": "uploaded",
      "to_status": "uploaded",
      "timestamp": "2026-08-31T09:00:00Z",
      "reason": "Document uploaded and stored",
      "request_id": "req-123",
      "extra_metadata": { "storage_path": "notice_document/xyz.pdf" }
    },
    {
      "id": "audit-uuid-2",
      "notice_id": "doc-uuid",
      "actor_id": "user-uuid",
      "from_status": "processing",
      "to_status": "extracted",
      "timestamp": "2026-08-31T09:01:00Z",
      "reason": "Extraction results saved",
      "request_id": "req-123",
      "extra_metadata": { "extraction_id": "ext-uuid" }
    },
    {
      "id": "audit-uuid-3",
      "notice_id": "draft-uuid",
      "actor_id": "user-uuid",
      "from_status": "extracted",
      "to_status": "drafted",
      "timestamp": "2026-08-31T09:05:00Z",
      "reason": "Draft created from extraction",
      "request_id": "req-123",
      "extra_metadata": {}
    },
    {
      "id": "audit-uuid-4",
      "notice_id": "draft-uuid",
      "actor_id": "user-uuid",
      "from_status": "drafted",
      "to_status": "in_review",
      "timestamp": "2026-08-31T09:10:00Z",
      "reason": "Submitted for editorial review",
      "request_id": "req-124",
      "extra_metadata": {}
    },
    {
      "id": "audit-uuid-5",
      "notice_id": "draft-uuid",
      "actor_id": "reviewer-uuid",
      "from_status": "in_review",
      "to_status": "approved",
      "timestamp": "2026-08-31T09:20:00Z",
      "reason": "All details verified and approved",
      "request_id": "req-125",
      "extra_metadata": { "reviewer_id": "reviewer-uuid", "notes": "Approved" }
    },
    {
      "id": "audit-uuid-6",
      "notice_id": "draft-uuid",
      "actor_id": "publisher-uuid",
      "from_status": "approved",
      "to_status": "published",
      "timestamp": "2026-08-31T09:30:00Z",
      "reason": "Notice published",
      "request_id": "req-126",
      "extra_metadata": { "published_notice_id": "draft-uuid", "canonical_post_id": "post-uuid" }
    }
  ]
  ```
- **Error Responses**:
  - `401 Unauthorized`: Missing or invalid Bearer token.
  - `403 Forbidden`: Citizen role.

---

## 9. Notice Archival & Withdrawal

### `POST /api/v1/notices/{notice_id}/archive`
Archive an active published notice.

- **Auth**: `require_role(ward_official, municipality_admin, super_admin)`
- **Query Parameters**: `reason` (string, optional)
- **Header**: `X-Request-ID` (optional, traced into audit log)
- **Behavior**: Transitions notice status to `"archived"`, hides it from the citizen public feed, and records a `NoticeAuditEvent` (`from_status="published"`, `to_status="archived"`).
- **Response `200 OK`**: `GovernmentNoticeResponse` with `status="archived"`.
- **Error Responses**: `401 Unauthorized`, `403 Forbidden`, `404 Not Found`.

### `POST /api/v1/notices/{notice_id}/withdraw`
Withdraw a published notice.

- **Auth**: Authenticated official (`ward_official`, `municipality_admin`, `super_admin`)
- **Query Parameters**: `reason` (string, default `"Withdrawn by publisher"`)
- **Behavior**: Soft-archives notice (`is_deleted=true`, `status="withdrawn"`), immediately removing it from citizen public notice listings.
- **Response `200 OK`**: `{"status": "withdrawn", "notice_id": "...", "reason": "..."}`.
- **Error Responses**: `401 Unauthorized`, `403 Forbidden`, `404 Not Found`.

### `DELETE /api/v1/notices/{notice_id}`
Soft-delete / archive a government notice.

- **Auth**: Authorized official (`notice_document_auth_check`)
- **Behavior**: Sets `is_deleted=true`.
- **Response `200 OK`**: `{"status": "archived", "notice_id": "..."}`.
- **Error Responses**: `401 Unauthorized`, `403 Forbidden`, `404 Not Found`.

---

## 10. Integration Enhancements & Contract Defect Fixes Changelog

During frontend integration of the Admin Portal with the verified backend, the following defects and schema gaps were identified and resolved while preserving complete backward compatibility:

1. **`GET /api/v1/notices` Full Response Serialization**:
   - *Issue*: `list_notices` previously returned a hardcoded dictionary with only 7 fields (`id`, `title_nepali`, `title_english`, `status`, `ward_number`, `issuer`, `created_at`), omitting essential metadata required by the frontend Publication History and notice management views (`category`, `published_date_bs`, `published_date_ad`, `summary_nepali`, `summary_english`, `priority`, `original_document_id`, `published_by_user_id`, `published_at`, `canonical_post_id`, `updated_at`).
   - *Resolution*: Upgraded `list_notices` to declare `response_model=List[GovernmentNoticeResponse]` and serialize all 17 fields directly from the database model.

2. **`GET /api/v1/notices/{notice_id}` Model Validation**:
   - *Issue*: Endpoint lacked an explicit `response_model` annotation and returned the raw ORM instance.
   - *Resolution*: Added `response_model=GovernmentNoticeResponse` and validated output with `GovernmentNoticeResponse.model_validate(notice)`.

3. **`GET /api/v1/notices/{notice_id}/audit-trail` Model & Timeline Resolution**:
   - *Issue*: Endpoint returned untyped `List[Dict[str, Any]]` and only queried `NoticeAuditEvent.notice_id == notice_id`. When querying by `draft.id` or published `notice.id`, initial document upload and OCR extraction events were omitted because they were logged with `notice_id = doc.id`.
   - *Resolution*: Added typed `NoticeAuditEventResponse` Pydantic schema (`response_model=List[NoticeAuditEventResponse]`). Enhanced `notice_service.get_audit_trail` to automatically resolve related document, draft, and publication identifiers so that querying by notice ID returns the entire unbroken chronological lifecycle.

4. **Dictionary Subscript Compatibility on Pydantic Models**:
   - *Issue*: Direct Python invocations in legacy test suites accessed response items via dictionary subscript syntax `item["id"]`.
   - *Resolution*: Added `__getitem__` method to `GovernmentNoticeResponse` and `NoticeAuditEventResponse` supporting both attribute access (`item.id`) and dictionary subscription (`item["id"]`).

5. **Router Function Name Collision Fix**:
   - *Issue*: Two distinct endpoints (`POST /{notice_id}/archive` and `DELETE /{notice_id}`) shared the exact same function name `archive_notice` in `backend/app/modules/notices/api.py`, causing Python module namespace collision during unit test imports.
   - *Resolution*: Renamed the `POST` handler to `archive_published_notice` while keeping HTTP routing, parameters, and `DELETE` handler completely intact.
