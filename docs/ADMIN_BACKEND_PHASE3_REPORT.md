# WardWise 2.0 — Admin Backend Phase 3 Completion Report

**Author**: Person 2 (Backend, OCR, Notice APIs, Persistence, Worker Integration, Security)  
**Branch**: `feature/admin-backend-integration`  
**Phase**: Phase 3 — Draft Management APIs  
**Date**: 2026-12-12  

---

## 1. Executive Summary

In Person 2 Phase 3, the minimum missing notice draft management APIs have been implemented, connected to the existing SQLAlchemy domain models (`NoticeDraft`, `NoticeDocument`, `ExtractionResult`, `ReviewDecision`, `GovernmentNotice`, `NoticeAuditEvent`), and encapsulated entirely within the `NoticeService` domain service.

No duplicate notice models or schemas were introduced. Original document files and OCR extraction results remain preserved and immutable. All field modifications are audited in `NoticeAuditEvent`.

---

## 2. Delivered Endpoints

All endpoints are registered under `/api/v1/notices/drafts`:

### 1. `GET /api/v1/notices/drafts`
- **Purpose**: Paginated listing of drafts with status filtering and administrative ward scoping.
- **Authentication**: `require_role(ward_official, municipality_admin, super_admin)`.
- **Query Filters**:
  - `status`: Validated against permissible lifecycle states (`drafted`, `in_review`, `approved`, `rejected`, `published`, `archived`). Returns `400 Bad Request` if invalid.
  - `ward_number`: Ward filtering.
  - `page`, `limit`: Paginated with total item and page counts.
- **Ward Scoping**:
  - `ward_official` accounts are automatically constrained to their assigned ward (`user.ward_number`).
  - Attempting cross-ward queries (`?ward_number=X` where `X != user.ward_number`) returns `403 Forbidden`.
  - `municipality_admin` and `super_admin` can view all wards or filter by any ward.

### 2. `GET /api/v1/notices/drafts/{draft_id}`
- **Purpose**: Retrieve comprehensive draft record.
- **Returned Data**:
  - Core draft fields (titles in Nepali/English, category, ward, issuer, dates BS/AD, summaries, priority, status).
  - Safe linked document metadata (`id`, `filename`, `mime_type`, `file_size_bytes`, `checksum_sha256`, `uploaded_at`). No storage internal paths or credentials exposed.
  - Extraction information (`raw_ocr_text`, `extracted_fields`, `confidence_scores`, `extraction_warnings`, `ai_provider`, `model_version`).
  - Review decision history list (`id`, `reviewer_user_id`, `decision`, `feedback_notes`, `reviewed_at`).
  - Publication state (`is_published`, `published_notice_id`, `canonical_post_id`, `published_at`).
- **Ward Scoping**: `ward_official` cannot retrieve drafts from another ward (`403 Forbidden`).

### 3. `PATCH /api/v1/notices/drafts/{draft_id}`
- **Purpose**: Field-level updates to draft metadata before approval.
- **Validation**: Strict Pydantic schema with `extra="forbid"`, regex/pattern checks on `priority`, and length constraints on titles and issuer.
- **Lifecycle Protection**:
  - Only drafts in `drafted`, `in_review`, or `rejected` status may be edited.
  - Editing `approved`, `published`, or `archived` drafts returns `400 Bad Request`.
  - Direct status modification via PATCH is forbidden (`400 Bad Request`). Status changes must pass through designated workflow endpoints (`submit-review`, `decide`, `publish`).
- **Cross-Ward Protection**:
  - `ward_official` cannot edit a draft in another ward (`403 Forbidden`).
  - `ward_official` cannot reassign a draft's `ward_number` to another ward (`403 Forbidden`).
- **Document Preservation**: Uploaded source documents and OCR extractions are never overwritten or deleted by metadata edits.
- **Audit System**: Automatically records a `NoticeAuditEvent` with `actor_id`, from/to statuses, and changed field lists.

---

## 3. Service Layer Architecture

All draft-related business logic resides in `backend/app/modules/notices/service.py` (`NoticeService`):
- `list_drafts(db, actor, status, ward_number, page, limit) -> Tuple[List[NoticeDraft], int]`
- `get_draft(db, draft_id, actor) -> Dict[str, Any]`
- `update_draft(db, draft_id, actor, payload, request_id) -> Dict[str, Any]`

The FastAPI route handlers in `backend/app/modules/notices/api.py` remain thin translation layers handling authentication dependencies, parameter unpacking, transaction commit, and schema response formatting.

---

## 4. Automated Verification Results

A comprehensive test suite was implemented in `backend/tests/test_admin_backend_phase3_drafts.py`:

| Test Name | Focus Area | Result |
|-----------|------------|--------|
| `test_draft_endpoints_unauthenticated_and_citizen_denied` | 401 on unauth, 403 on citizen across list/get/patch | **PASSED** |
| `test_list_drafts_pagination_and_status_filtering` | Pagination math, limit/offset, total counts, status validation | **PASSED** |
| `test_ward_scoping_and_cross_ward_protection` | Automatic ward scoping, cross-ward query/get/patch rejection | **PASSED** |
| `test_get_draft_detail_with_document_extraction_reviews_and_publication` | Safe document metadata, extraction payload, reviews, publication state | **PASSED** |
| `test_update_draft_fields_validation_audit_and_preservation` | Field patching, extra-field 422, status mutation 400, audit event logging, doc preservation | **PASSED** |
| `test_update_draft_lifecycle_restrictions` | 400 rejection on attempting to edit approved or published notices | **PASSED** |

### Regression Test Suite Results
- `test_admin_backend_phase1_security.py`: **3 passed**
- `test_admin_backend_phase2_ocr_integration.py`: **5 passed**
- `test_admin_backend_phase3_drafts.py`: **6 passed**
- Notice domain & service tests (`test_notice_domain.py`, `test_notice_service_and_events.py`, `test_phase7_notices_api.py`, `test_phase7_notice_integration.py`): **23 passed**
- **Total: 37 passed, 0 failed.**

---

## 5. Handoff Notes for Person 1 (Admin Portal Frontend)

- Contract updated in `docs/ADMIN_API_CONTRACT.md` (Section 4).
- Use `GET /api/v1/notices/drafts` for the admin draft list table with pagination and status tabs.
- Use `GET /api/v1/notices/drafts/{id}` to load the draft review & editing panel (contains OCR extraction fields, confidence scores, original PDF/image metadata, and prior review notes).
- Use `PATCH /api/v1/notices/drafts/{id}` to save edits to title, summaries, ward, issuer, or priority. Do not pass `status` in this payload; use `POST /drafts/{id}/submit-review` when ready for editorial sign-off.
