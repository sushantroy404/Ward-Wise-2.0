# WardWise 2.0 — Admin Portal Feasibility Audit

**Branch Audited:** `feature/backend-complete-integration`  
**Audit Type:** Strictly Read-Only Architecture & Security Audit  
**Scope:** Feasibility of adding an Admin Portal (`/admin`) for creating, reviewing, editing, and publishing official notices without duplicating backend infrastructure.

---

## 1. Executive Summary

WardWise 2.0 already possesses the core backend domain models (`NoticeDocument`, `ExtractionResult`, `NoticeDraft`, `ReviewDecision`, `GovernmentNotice`, `PublicationRecord`, `NoticeAuditEvent`), role-based access control (`UserRole`, `require_role`), separation-of-duties enforcement (`NoticeService.review_decision`), idempotent canonical feed publishing (`NoticeService.publish` → `PostService.create_post`), file storage (`StorageService`), and Gemini Vision OCR (`GeminiVisionEngine` / `NoticeOCRJobHandler`).

However, **an Admin Portal cannot be built purely on the frontend today** because:
1. **Frontend:** `frontend/src` has no real authentication, session/token handling, or HTTP API client (`frontend/src/services/` is empty; `App.tsx` uses `MOCK_CURRENT_USER`). All notice UI in `frontend/src/features/government-notices/` is citizen-facing and read-only.
2. **Backend Gaps:** `backend/app/modules/notices/api.py` lacks draft-management endpoints (`GET /drafts`, `GET /drafts/{draft_id}`, `PATCH /drafts/{draft_id}`), wires `POST /{document_id}/process-ocr` to a no-op `_dummy_ocr_task`, has a double `/notices/notices` prefix from `backend/app/api/v1/api.py`, and has an authorization gap on `GET /{notice_id}/extraction`.

**Final Decision:** **OPTION C — FRONTEND + LIMITED BACKEND FEATURES** (reusing all existing models, auth, storage, OCR/Gemini, and feed infrastructure).

---

## 2. Current Architecture Overview

- **Frontend:** React 19 + TypeScript + Vite 6 + React Router v7 + Tailwind CSS 3 (`frontend/package.json`). Currently operates entirely on mock adapters (`*MockAdapter.ts`, `mockData.ts`).
- **Backend:** FastAPI + SQLAlchemy Async + Alembic (`backend/app/main.py`, `backend/app/api/v1/api.py`). Modular domain layout under `backend/app/modules/{ai,communities,events,explore,grievances,notices,notifications}` sharing central `User`, `Post`, `StorageService`, and `JobQueue`.

---

## 3. Frontend Findings

1. **Can we add `/admin` without restructuring the citizen-facing app?**  
   **Yes (Verified).** `ROUTES.admin = '/admin'` is already reserved in `frontend/src/app/routes.ts` (line 16) and `frontend/src/app/App.tsx` (lines 277–285), currently rendering `<RoutePlaceholder title="Admin" />`.
2. **Can existing authentication identify an authenticated administrator?**  
   **Not yet in frontend (Verified).** `frontend/src/app/App.tsx` (lines 52–57) hardcodes `MOCK_CURRENT_USER` (`id: 'user-sita'`). There is no login page, JWT storage, or `AuthContext`, and `frontend/src/services/` contains only `.gitkeep`.
3. **Does the frontend have a reliable way to determine admin permissions?**  
   **Not yet (Verified).** Once connected to `POST /api/v1/auth/login` and `GET /api/v1/auth/me`, `UserResponse.role` (`ward_official`, `municipality_admin`, `super_admin`) can drive UX route guards. Server-side `require_role` remains the authoritative enforcement.
4. **Which existing components can be reused?**  
   - `AppLayout` (`frontend/src/components/layout/AppLayout.tsx`)
   - `Button`, `Card`, `IconButton`, `Input` (`frontend/src/components/common/`)
   - `NoticeCard`, `NoticeMetadataCard`, `NoticeAttachmentList`, `NoticePriorityBadge`, `NoticeFilters` (`frontend/src/features/government-notices/components/`)
   - Design tokens (`frontend/src/styles/tokens.ts`, `frontend/src/styles/index.css`)
5. **What new frontend pages/components are required?**  
   - Central HTTP API client + auth/session provider (`AuthContext`, `LoginPage`, `AdminRouteGuard` for UX).
   - Admin Portal feature (`frontend/src/features/admin/`): Dashboard, Notice Queue (`drafted`, `in_review`, `approved`, `rejected`, `published`), Upload/OCR Import modal/page, Draft Review & Edit form, Approve/Reject/Publish actions, and Audit Trail viewer.
6. **Existing notice-management features:**  
   `frontend/src/features/government-notices/` only implements citizen-facing listing (`GovernmentNoticesPage`) and detail (`NoticeDetailPage`) backed by `mockData.ts`.
7. **Frontend test baseline:** `npm test` (`vitest run`) passes **9 test files / 51 tests**.

---

## 4. Backend Findings

- **Single Provider & Pipeline:** `GeminiVisionEngine` (`backend/app/modules/notices/gemini_vision_engine.py`) wraps `AIProvider` (`GeminiAdapter` / `FakeProvider`). `NoticeOCRJobHandler` (`backend/app/modules/notices/jobs.py`) handles PDF page caps, encrypted PDF rejection, concurrency semaphore, and temp-file cleanup.
- **Feed Integration:** `NoticeService.publish` (`backend/app/modules/notices/service.py`, lines 457–572) creates a canonical `Post` via `PostService.create_post(..., source_type="notice", source_id=draft.id, system=True)` and records a `PublicationRecord`.
- **Router Prefix Mismatch (Verified):** `backend/app/api/v1/api.py` (line 50) mounts `notices.router` with `prefix="/notices"`, while `backend/app/modules/notices/api.py` (line 32) also sets `APIRouter(prefix="/notices")`. Actual OpenAPI paths are `/api/v1/notices/notices/...`.

---

## 5. Authentication and Authorization Findings

- **Mechanism:** JWT Bearer (`HTTPBearer` in `backend/app/core/dependencies.py`). `POST /api/v1/auth/login` and `GET /api/v1/auth/me` (`backend/app/api/v1/endpoints/auth.py`).
- **Roles (`UserRole` in `backend/app/models/user.py`):** `citizen`, `ward_official`, `municipality_admin`, `super_admin`.
- **Server-Side Enforcement:** `require_role(UserRole.WARD_OFFICIAL, UserRole.MUNICIPALITY_ADMIN, UserRole.SUPER_ADMIN)` protects all write endpoints in `backend/app/modules/notices/api.py`.
- **Separation of Duties (`NoticeService.review_decision`, lines 401–404):** Enforced server-side; a reviewer cannot approve/reject their own `NoticeDraft` (`draft.created_by_user_id == reviewer.id` → `403 Forbidden`).

---

## 6. Existing Database Models and Relationships

All notice models live in `backend/app/modules/notices/models.py` and are registered in `backend/app/models/registry.py`:
- `NoticeDocument` (`notice_documents`): `id`, `filename`, `storage_path`, `mime_type`, `file_size_bytes`, `checksum_sha256`, `uploaded_by_user_id`, soft-delete fields. Relationship: `extractions`.
- `ExtractionResult` (`extraction_results`): `id`, `document_id` (FK `notice_documents.id`), `raw_ocr_text`, `extracted_fields` (JSON), `confidence_scores` (JSON), `extraction_warnings` (JSON), `ai_provider`, `model_version`. Relationships: `document`, `drafts`.
- `NoticeDraft` (`notice_drafts`): `id`, `extraction_id` (FK `extraction_results.id`), `title_nepali`, `title_english`, `category`, `ward_number`, `issuer`, `published_date_bs`, `published_date_ad`, `summary_nepali`, `summary_english`, `priority`, `status` (`drafted`, `in_review`, `approved`, `rejected`, `published`), `created_by_user_id`. Relationships: `extraction`, `reviews`.
- `ReviewDecision` (`notice_review_decisions`): `id`, `draft_id` (FK `notice_drafts.id`), `reviewer_user_id`, `decision`, `feedback_notes`, `reviewed_at`.
- `GovernmentNotice` (`government_notices`): `id` (1:1 with `NoticeDraft.id`), `title_nepali`, `title_english`, `category`, `ward_number`, `issuer`, `published_date_bs`, `published_date_ad`, `summary_nepali`, `summary_english`, `priority`, `status` (`published`, `archived`, `withdrawn`), `original_document_id` (FK `notice_documents.id`), `published_by_user_id`, `published_at`, `canonical_post_id`.
- `PublicationRecord` (`notice_publication_records`): `id`, `notice_id` (FK `government_notices.id`), `canonical_post_id`, `published_by_user_id`, `notified_ward`, `channels_dispatched`.
- `NoticeAuditEvent` (`notice_audit_events`): `id`, `notice_id`, `actor_id`, `from_status`, `to_status`, `timestamp`, `reason`, `request_id`, `extra_metadata`.
- `Post` (`posts` in `backend/app/models/post.py`): Canonical citizen feed post linked via `source_type="notice"`, `source_id=notice.id`.

---

## 7. Complete Notice API Inventory (`backend/app/modules/notices/api.py`)

Note: Currently mounted at `/api/v1/notices/notices/...` due to double prefix.

| Method | Path (Router-Relative) | Auth | Authorization | Request | Response | Implementation | Reusable |
|---|---|---|---|---|---|---|---|
| `POST` | `/upload-document` | Yes | `require_role(WARD_OFFICIAL, MUNICIPALITY_ADMIN, SUPER_ADMIN)` | `UploadFile` | `NoticeDocumentUploadResponse` | Complete | Yes |
| `POST` | `/{document_id}/process-ocr` | Yes | `require_role(WARD_OFFICIAL, MUNICIPALITY_ADMIN, SUPER_ADMIN)` | Path `document_id` | `NoticeExtractionStartResponse` | **Partial (`_dummy_ocr_task` no-op)** | Needs wiring |
| `POST` | `/drafts` | Yes | `require_role(WARD_OFFICIAL, MUNICIPALITY_ADMIN, SUPER_ADMIN)` | `NoticeMetadata` + `extraction_id` | `dict` (`id`, `title_nepali`, `status`, `created_by_user_id`) | Complete | Yes |
| `POST` | `/drafts/{draft_id}/submit-review` | Yes | `require_role(WARD_OFFICIAL, MUNICIPALITY_ADMIN, SUPER_ADMIN)` | Path `draft_id` | `dict` (`id`, `status`) | Complete | Yes |
| `POST` | `/drafts/{draft_id}/decide` | Yes | `require_role(...)` + Separation of Duties | `NoticeReviewRequest` | `NoticeReviewResponse` | Complete | Yes |
| `POST` | `/publish/{draft_id}` | Yes | `require_role(WARD_OFFICIAL, MUNICIPALITY_ADMIN, SUPER_ADMIN)` | Path `draft_id` | `GovernmentNoticeResponse` | Complete (idempotent) | Yes |
| `POST` | `/{notice_id}/archive` | Yes | `require_role(WARD_OFFICIAL, MUNICIPALITY_ADMIN, SUPER_ADMIN)` | Query `reason` | `GovernmentNoticeResponse` | Complete | Yes |
| `GET` | `/{notice_id}/audit-trail` | Yes | `require_role(WARD_OFFICIAL, MUNICIPALITY_ADMIN, SUPER_ADMIN)` | Path `notice_id` | `List[dict]` | Complete | Yes |
| `GET` | `""` | No | Public | `status`, `ward_number`, `authority`, `limit`, `offset` | `List[dict]` | Partial (allows non-published status) | Yes (with filter fix) |
| `GET` | `/{notice_id}` | No | Public | Path `notice_id` | `GovernmentNotice` ORM | Complete | Yes |
| `GET` | `/{notice_id}/document` | Yes | `notice_document_auth_check` | Path `notice_id` | `dict` (`signed_url`, `sha256`, `mime_type`) | Complete | Yes |
| `GET` | `/{notice_id}/extraction` | Yes | `get_current_user` (**Missing role check**) | Path `notice_id` | `ExtractionResult` ORM | **Partial (no role check, queries `GovernmentNotice` only)** | Needs fix |
| `POST` | `/{notice_id}/reprocess` | Yes | `notice_document_auth_check` | Path `notice_id` | `dict` (`status`, `job_id`, `notice_id`) | Complete | Yes |
| `DELETE` | `/{notice_id}` | Yes | `notice_document_auth_check` | Path `notice_id` | `dict` (`status`, `notice_id`) | Complete | Yes |
| `POST` | `/{notice_id}/withdraw` | Yes | `notice_document_auth_check` | Query `reason` | `dict` (`status`, `notice_id`) | Complete | Yes |
| `GET` | `/{notice_id}/audit` | Yes | `notice_document_auth_check` | Path `notice_id` | `List[dict]` | Complete | Yes |

---

## 8. Notice Lifecycle Analysis

| Step | Capability | Classification | Evidence |
|---|---|---|---|
| 1 | Upload PDF/image | **IMPLEMENTED AND WORKING** | `POST /upload-document` → `NoticeService.attach_document` → `StorageService.save_file` |
| 2 | Extract text (OCR) | **IMPLEMENTED BUT INCOMPLETE** | `NoticeOCRJobHandler` & `GeminiVisionEngine` exist in `jobs.py`/`gemini_vision_engine.py`, but `POST /{document_id}/process-ocr` invokes `_dummy_ocr_task` (`api.py:38-40, 100`) |
| 3 | Send extracted content to Gemini | **IMPLEMENTED BUT INCOMPLETE** | `GeminiVisionEngine.extract` exists, not wired into `process-ocr` route |
| 4 | Generate structured notice info | **IMPLEMENTED BUT INCOMPLETE** | `NoticeService.save_extraction` exists, not triggered by `process-ocr` route |
| 5 | Save unpublished notice/draft | **IMPLEMENTED AND WORKING** | `POST /drafts` → `NoticeService.create_draft` (`NoticeDraft`) |
| 6 | Review and edit extracted info | **NOT IMPLEMENTED (API)** | No `GET /drafts`, `GET /drafts/{draft_id}`, or `PATCH /drafts/{draft_id}` endpoints in `api.py` |
| 7 | Explicit human approval | **IMPLEMENTED AND WORKING** | `POST /drafts/{draft_id}/submit-review` & `POST /drafts/{draft_id}/decide` (with separation of duties) |
| 8 | Publish official notice | **IMPLEMENTED AND WORKING** | `POST /publish/{draft_id}` → `NoticeService.publish` (idempotent) |
| 9 | Visible in citizen-facing feed | **IMPLEMENTED AND WORKING** | `NoticeService.publish` calls `PostService.create_post(source_type="notice", source_id=draft.id, system=True)` |
| 10 | Track creator/editor/approver/publisher | **IMPLEMENTED AND WORKING** | `NoticeDraft.created_by_user_id`, `ReviewDecision.reviewer_user_id`, `GovernmentNotice.published_by_user_id`, `NoticeAuditEvent` |

---

## 9. Security Findings (with Severity)

1. **[MEDIUM] Missing Role Check on `GET /{notice_id}/extraction` (`backend/app/modules/notices/api.py:383-408`):**  
   Uses `Depends(get_current_user)` without `require_role` or `notice_document_auth_check`. Any authenticated `CITIZEN` can read raw OCR text and extraction warnings.
2. **[MEDIUM] Public `GET /notices` (`list_notices`, `api.py:292-326`) Allows Non-Published Statuses:**  
   Unauthenticated callers can pass `status=archived` or `status=withdrawn` (or omit `status` to list non-published notices).
3. **[LOW] Default `SECRET_KEY` in `backend/app/core/config.py:29`:**  
   Hardcoded fallback string (`"wardwise-super-secret-key-change-in-production-2026-xyz"`) if env var is unset in production.
4. **[VERIFIED SAFE] Privileges, IDOR, Audit, Idempotency:**  
   - Ordinary citizens receive `403 Forbidden` on all `require_role` write routes.
   - Acting user is derived from JWT `sub` in `get_current_user_optional` (`dependencies.py:26-35`), never from request body.
   - `StorageService.save_file` (`core/storage.py:16-50`) enforces extension allowlists and `MAX_UPLOAD_SIZE_BYTES` (10 MB).
   - `NoticeService.publish` checks `GovernmentNotice.id == draft.id` before creating a `Post`, preventing duplicate feed posts on repeated publish calls.

---

## 10. Existing Functionality That Can Be Reused

- Auth & RBAC: `POST /api/v1/auth/login`, `GET /api/v1/auth/me`, `require_role`, `UserRole`.
- Models & Storage: All 7 notice ORM models, `StorageService`, `PostService`.
- Pipeline & Workflow: `NoticeService` lifecycle methods, separation-of-duties, `NoticeAuditEvent`, `NoticeOCRJobHandler`, `GeminiVisionEngine`.
- Frontend UI: `AppLayout`, `common/*`, `government-notices/components/*`, `ROUTES.admin`.

---

## 11. Missing Functionality

1. **Backend:**
   - `GET /drafts` (filterable queue list for admin portal).
   - `GET /drafts/{draft_id}` (draft + linked `ExtractionResult` + `ReviewDecision` history).
   - `PATCH /drafts/{draft_id}` (edit extracted fields while in `drafted` / `rejected` state).
   - Wiring `POST /{document_id}/process-ocr` to actual `NoticeOCRJobHandler` / `GeminiVisionEngine` + `save_extraction` instead of `_dummy_ocr_task`.
   - Fixing `GET /{notice_id}/extraction` role check + supporting extraction lookup by `document_id` or `draft_id`.
   - Fixing double `/notices/notices` prefix in `backend/app/api/v1/api.py` (or `notices/api.py`).
2. **Frontend:**
   - HTTP API client (`fetch` wrapper with Bearer token + error envelope handling).
   - `AuthContext` + `LoginPage` + UX `AdminRouteGuard`.
   - `frontend/src/features/admin/` pages/components (Dashboard, Notice Queue, Upload/OCR, Review/Edit, Publish, Audit Trail).

---

## 12. Exact Frontend Files/Components to Add

- `frontend/src/services/apiClient.ts`
- `frontend/src/features/auth/` (`AuthContext.tsx`, `LoginPage.tsx`, `types.ts`)
- `frontend/src/features/admin/` (`AdminDashboardPage.tsx`, `AdminNoticeQueuePage.tsx`, `AdminNoticeUploadModal.tsx`, `AdminNoticeReviewPage.tsx`, `adminApi.ts`, `types.ts`, `index.ts`)
- Update `frontend/src/app/App.tsx` (replace `RoutePlaceholder` on `ROUTES.admin` and wire `AuthProvider`).

---

## 13. Exact Backend Files to Change

- `backend/app/modules/notices/api.py` (add `GET /drafts`, `GET /drafts/{draft_id}`, `PATCH /drafts/{draft_id}`; wire `process-ocr` to real OCR/Gemini handler; add `notice_document_auth_check` to `GET /{notice_id}/extraction`; default `list_notices` to `status="published"` for public callers).
- `backend/app/modules/notices/service.py` (add `list_drafts`, `get_draft`, `update_draft` with audit logging).
- `backend/app/api/v1/api.py` (remove duplicate `/notices` prefix or align with `notices/api.py`).

---

## 14. Recommended Minimum Implementation Architecture

```
Admin UI (/admin)
  ├── Login -> POST /api/v1/auth/login -> JWT Bearer
  ├── Queue -> GET /api/v1/notices/drafts
  ├── Upload & OCR -> POST /upload-document -> POST /{doc_id}/process-ocr (NoticeOCRJobHandler + GeminiVisionEngine)
  ├── Review & Edit -> GET /drafts/{id} -> PATCH /drafts/{id} -> POST /drafts/{id}/submit-review
  ├── Approve/Reject -> POST /drafts/{id}/decide (Separation of Duties enforced)
  └── Publish -> POST /publish/{draft_id} -> GovernmentNotice + PostService.create_post (Citizen Feed)
```

---

## 15. Potential Integration Risks

- **Separation of duties in single-admin dev/demo:** If only one admin account exists, `NoticeService.review_decision` blocks self-approval (`403`). Requires either two seeded accounts (`ward_official` + `municipality_admin`) or configurable toggle for local dev.
- **Double prefix `/api/v1/notices/notices`:** Must be resolved before frontend API integration so paths match `docs/api/notices.md`.

---

## 16. Test Coverage and Missing Tests

- **Verified Passing:**
  - Frontend: `vitest run` — **9 files, 51 tests passed** (all mock-backed).
  - Backend P3 notice/verification/hardening tests cover upload, review, separation of duties, idempotent publish, and audit trail.
- **Missing Tests:**
  - `GET /drafts`, `GET /drafts/{draft_id}`, `PATCH /drafts/{draft_id}` (not yet implemented).
  - Real `process-ocr` end-to-end extraction saving `ExtractionResult`.
  - Role check enforcement on `GET /{notice_id}/extraction`.

---

## 17. Final Recommendation

### **OPTION C — FRONTEND + LIMITED BACKEND FEATURES**

**Rationale:** All core infrastructure (auth, RBAC, storage, `NoticeDocument`, `ExtractionResult`, `NoticeDraft`, `ReviewDecision`, `GovernmentNotice`, `NoticeAuditEvent`, `GeminiVisionEngine`, and `PostService` feed publishing) already exists and is reusable. However, three essential notice-management APIs (`GET /drafts`, `GET /drafts/{draft_id}`, `PATCH /drafts/{draft_id}`) do not exist yet, `POST /{document_id}/process-ocr` currently invokes a no-op `_dummy_ocr_task`, and `GET /{notice_id}/extraction` lacks a role check. These minimal additions/fixes are strictly required before an Admin Portal can function safely.

### Proposed Two-Person Work Split
- **Person 1 (Admin Frontend & Integration):**
  - Build `apiClient.ts`, `AuthContext` + `LoginPage`, and `frontend/src/features/admin/` (Dashboard, Notice Queue, Upload/OCR import, Draft Review/Edit form, Approve/Publish/Withdraw UI, Audit Trail viewer) wired to `/admin`.
  - Align `backend/app/api/v1/api.py` router prefix (`/api/v1/notices`).
- **Person 2 (Minimal Backend Additions & Security Fixes):**
  - Add `GET /drafts`, `GET /drafts/{draft_id}`, and `PATCH /drafts/{draft_id}` to `notices/api.py` + `notices/service.py`.
  - Wire `POST /{document_id}/process-ocr` to `NoticeOCRJobHandler` / `GeminiVisionEngine`.
  - Add `notice_document_auth_check` to `GET /{notice_id}/extraction` and restrict public `GET /notices` to `status="published"` by default, with regression tests.
