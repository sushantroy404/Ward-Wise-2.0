# WardWise 2.0 — Admin Portal Feasibility Audit (Second-Pass Verification)

**Type:** Strictly Read-Only Verification  
**Target:** `audits/ADMIN_PORTAL_FEASIBILITY_AUDIT.md`

---

## Verification Summary (9 Items)

### 1. `POST /{document_id}/process-ocr` invokes `_dummy_ocr_task` instead of `NoticeOCRJobHandler`
- **Status:** **VERIFIED**
- **Evidence:**
  - `backend/app/modules/notices/api.py` lines 38–40 define `def _dummy_ocr_task(document_id: str) -> None: pass`.
  - `process_ocr` (`api.py` lines 86–108) calls `notice_service.start_processing(..., job_queue=background_jobs, ..., ocr_task_fn=_dummy_ocr_task)`.

### 2. `NoticeOCRJobHandler` can be connected to the existing job queue without creating another processing system
- **Status:** **PARTIALLY VERIFIED (with newly discovered wiring & interface gaps)**
- **Evidence:**
  - `backend/app/services/job_queue.py` (`JobQueue`, `JobWorker`, `job_handler_registry`) and `backend/app/worker.py` (`register_core_handlers`) already exist.
  - `backend/app/worker.py` line 29 calls `register_notice_jobs_and_policies()` with **no `handler` argument** (`handler=None`), so `"notice.process_document"` is never registered in `job_handler_registry` (`backend/app/modules/notices/jobs.py` lines 154–155).
  - **Missed Risk #1 (Interface Mismatch):** `NoticeOCRJobHandler.handle` (`jobs.py` line 111) calls `self.ocr_engine.extract(data, content_type=...)`, whereas `GeminiVisionEngine.extract` (`backend/app/modules/notices/gemini_vision_engine.py` lines 54–59) expects `(document_bytes_or_stream, mime, languages=None)`.
  - **Missed Risk #2 (Storage & Repo Gap):** `NoticeOCRJobHandler.handle` (`jobs.py` lines 88–120) expects `self.storage.get_stream(doc["storage_key"])` and a `document_repo` with `get_extraction`, `get_document`, `save_extraction`, and `update_document_status`, which only exist as `FakeDocRepo` in tests (`backend/tests/test_phase6_ocr_jobs.py`).
  - **Missed Risk #3 (Two Queue Systems):** `process_ocr` uses `background_jobs` (`backend/app/core/background.py`, `FastAPI BackgroundTasks`), while `reprocess_notice_document` (`api.py` line 432) uses `JobQueue(db)`.

### 3. `GET /drafts`, `GET /drafts/{draft_id}`, and `PATCH /drafts/{draft_id}` are genuinely missing
- **Status:** **VERIFIED**
- **Evidence:** Inspecting `app.openapi()['paths']` yields only `POST /api/v1/notices/notices/drafts`, `POST .../drafts/{draft_id}/submit-review`, and `POST .../drafts/{draft_id}/decide`. No `GET` or `PATCH`/`PUT` routes exist for `/drafts`.

### 4. Double `/notices/notices` prefix is present in actual registered FastAPI routes
- **Status:** **VERIFIED**
- **Evidence:** `app.openapi()['paths']` registers all 15 notice routes under `/api/v1/notices/notices...` (e.g., `/api/v1/notices/notices`, `/api/v1/notices/notices/upload-document`, `/api/v1/notices/notices/publish/{draft_id}`) because `backend/app/api/v1/api.py` line 50 mounts `notices.router` with `prefix="/notices"` and `backend/app/modules/notices/api.py` line 32 sets `APIRouter(prefix="/notices")`.

### 5. `GET /{notice_id}/extraction` allows ordinary authenticated citizens to access extraction data
- **Status:** **VERIFIED**
- **Evidence:** `get_notice_extraction` (`backend/app/modules/notices/api.py` lines 383–408) only depends on `current_user: User = Depends(get_current_user)` with no `require_role` or `notice_document_auth_check` check.

### 6. Public notice listing can expose unpublished, archived, or withdrawn notices
- **Status:** **VERIFIED**
- **Evidence:** `list_notices` (`backend/app/modules/notices/api.py` lines 292–326) has no auth dependency and filters `GovernmentNotice.is_deleted == False`. `status` defaults to `None`; if omitted or set to `withdrawn`/`archived`, non-published notices are returned.

### 7. Existing authentication endpoints and JWT implementation can support a real frontend login/session flow
- **Status:** **VERIFIED**
- **Evidence:**
  - `POST /api/v1/auth/login` and `GET /api/v1/auth/me` (`backend/app/api/v1/endpoints/auth.py` lines 23–39) issue/verify JWT Bearer tokens (`create_access_token`, `decode_access_token` in `backend/app/core/security.py`).
  - `BACKEND_CORS_ORIGINS` (`backend/app/core/config.py` lines 34–39) includes `http://localhost:5173` and `http://127.0.0.1:5173` for Vite.

### 8. Publishing, approval, and separation-of-duties behavior work as described
- **Status:** **VERIFIED**
- **Evidence:**
  - `NoticeService.review_decision` (`backend/app/modules/notices/service.py` lines 400–404) raises `ForbiddenException` when `self.separation_of_duties_enabled and draft.created_by_user_id == reviewer.id`.
  - `NoticeService.publish` (`service.py` lines 474–501) checks `GovernmentNotice.id == draft.id` for idempotency before calling `post_service.create_post(..., source_type="notice", source_id=draft.id, system=True)`.

### 9. Existing tests genuinely cover these behaviors or only mock them
- **Status:** **VERIFIED (Mixed: real DB for API/service lifecycle; mocks/fakes for OCR job handler)**
- **Evidence:**
  - `backend/tests/test_phase6_ocr_jobs.py` uses `FakeDocRepo` (line 19) and `FakeOCREngine` (line 47) — it does **not** test `NoticeOCRJobHandler` against real `NoticeDocument` / `ExtractionResult` ORM models, `StorageService`, or `GeminiVisionEngine`.
  - `backend/tests/test_phase7_notices_api.py`, `test_phase8_review_publish.py`, and `test_notice_service_and_events.py` test real `AsyncSession` DB + FastAPI endpoints.

---

## Additional Risks Missed by First Audit
1. **Unwired `worker.py` Handler:** `backend/app/worker.py:29` calls `register_notice_jobs_and_policies()` without a handler, leaving `"notice.process_document"` unregistered even in the worker process.
2. **`NoticeOCRJobHandler` ↔ `GeminiVisionEngine` / `StorageService` Contract Mismatch:** `jobs.py` expects `ocr_engine.extract(..., content_type=...)`, `storage.get_stream(...)`, and a `document_repo` interface that only exists as `FakeDocRepo` in tests.
3. **Dual Background Execution Paths:** `process_ocr` uses `FastAPI BackgroundTasks` (`core/background.py`), whereas `reprocess_notice_document` uses persistent `JobQueue(db)` (`services/job_queue.py`). Standardizing `process_ocr` on `JobQueue(db)` avoids losing OCR jobs on server restart.
