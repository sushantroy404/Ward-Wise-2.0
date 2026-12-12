# Admin Backend Phase 2 Report: Persistent Notice OCR Pipeline & JobQueue Integration

## 1. Phase Metadata
- **Phase Completed**: Person 2 Phase 2 — Notice OCR System & JobQueue Architecture Integration
- **Branch**: `feature/admin-backend-integration`
- **Developer Role**: Person 2 (Backend, OCR, Notice APIs, Worker, Persistence, Security)

---

## 2. Files Changed & Created

### Files Created
- `backend/app/modules/notices/repositories.py`: Production `SQLAlchemyNoticeDocumentRepository` persistence adapter for notice document retrieval, extraction record persistence, idempotency checks, and audit event status transitions.
- `backend/tests/test_admin_backend_phase2_ocr_integration.py`: End-to-end integration test suite validating worker registration, document upload, JobQueue claiming, Gemini OCR processing, database persistence, failure/retry handling, and versioned reprocessing.
- `docs/ADMIN_BACKEND_PHASE2_REPORT.md`: This comprehensive Phase 2 completion report.

### Files Modified
- `backend/app/modules/notices/jobs.py`:
  - Updated `NoticeOCRJobHandler.handle` to retrieve storage keys from either `storage_key` or `storage_path` without file duplication, invoke OCR engines with backwards-compatible argument parsing, and safely clean up temporary disk files in `finally`.
  - Added `get_default_ocr_engine()` factory (instantiates `GeminiVisionEngine` with `GeminiAdapter` when `GEMINI_API_KEY` is present, or `FakeProvider` fallback).
  - Added `default_notice_process_document_handler` to instantiate `AsyncSessionLocal`, `StorageService`, and `SQLAlchemyNoticeDocumentRepository` for the background worker.
  - Updated `register_notice_jobs_and_policies` to automatically register `default_notice_process_document_handler` for `notice.process_document` in `job_handler_registry` when no custom handler is supplied.
- `backend/app/modules/notices/gemini_vision_engine.py`:
  - Reconciled `GeminiVisionEngine.extract` signature to accept `document_bytes_or_stream`, positional or keyword `mime`, and keyword `content_type` (`effective_mime = content_type or mime or "application/pdf"`).
  - Configured provider exception re-raising so transient failures trigger retry behavior and dead-letter queue conventions rather than silently returning empty extraction records with zero confidence.
- `backend/app/modules/ai/fake_provider.py`:
  - Updated `FakeProvider.extract_document_data` to support `GeminiVisionOCRSchema` mock outputs and `custom_responses` overrides.
- `backend/app/modules/notices/api.py`:
  - Standardized `upload_notice_document` (`POST /api/v1/notices/upload-document`) to submit OCR processing to persistent database `JobQueue` (`notice.process_document`, version 1, idempotency key `ocr-{doc.id}-v1`).
  - Standardized `process_ocr` (`POST /api/v1/notices/{document_id}/process-ocr`) to submit directly to persistent `JobQueue` rather than using in-memory FastAPI `BackgroundTasks` with placeholder tasks.
- `docs/ADMIN_API_CONTRACT.md`:
  - Updated contract with persistent JobQueue behavior for document upload, manual OCR processing, and versioned notice document reprocessing.

---

## 3. Worker Registration Changes
- **Previous Issue**: `backend/app/worker.py` invoked `register_notice_jobs_and_policies()` without passing a handler, leaving `job_handler_registry` without any handler for `"notice.process_document"`.
- **Correction**:
  - Implemented `default_notice_process_document_handler` in `backend/app/modules/notices/jobs.py`, which acquires a scoped database session (`AsyncSessionLocal()`), initializes `StorageService(db=db)` and `SQLAlchemyNoticeDocumentRepository(db=db)`, retrieves the configured `GeminiVisionEngine`, and processes the payload.
  - `register_notice_jobs_and_policies()` defaults to registering this production handler.
  - Verified via `worker.health_check()["registered_handlers"]` that `"notice.process_document"` is actively registered and executable.

---

## 4. OCR Interface Corrections
- **Previous Issue**: `NoticeOCRJobHandler` called `ocr_engine.extract(data, content_type=...)` as a keyword argument, whereas `GeminiVisionEngine.extract` expected positional `mime: str`, and test fake engines expected `(file_bytes, content_type)`.
- **Correction**:
  - `GeminiVisionEngine.extract` now accepts `(document_bytes_or_stream, mime=None, languages=None, *, content_type=None, **kwargs)`.
  - Normalizes `effective_mime = (content_type or mime or "application/pdf").lower().split(";")[0].strip()`.
  - `NoticeOCRJobHandler.handle` executes with fallback support across both keyword `content_type=...` and positional `content_type` invocations.
  - Swallowing of provider exceptions in `GeminiVisionEngine` was removed; provider exceptions are logged and re-raised to allow persistent queue retry mechanisms to function.

---

## 5. Storage Integration
- **Integration**:
  - Connected `NoticeOCRJobHandler` to the real `StorageService` interface (`storage.get_stream(storage_key)`).
  - Reconciled model column differences: retrieves storage key from either `storage_key` or `storage_path`.
  - Temporary processing files are allocated via `tempfile.mkstemp(prefix="wardwise_ocr_", suffix=".bin")` and guaranteed to be deleted in `finally:` blocks.
  - Reused existing storage policies (`purpose="notice_document"`, 20MB limit, allowed MIME types: PDF, PNG, JPEG).

---

## 6. Database Persistence
- **SQLAlchemy Adapter**:
  - Implemented `SQLAlchemyNoticeDocumentRepository` in `backend/app/modules/notices/repositories.py`.
  - `get_document(doc_id)`: Fetches active `NoticeDocument` record.
  - `get_extraction(doc_id, version)`: Queries existing `ExtractionResult` records matching the requested version to ensure idempotency.
  - `save_extraction(notice_document_id, version, output)`: Inserts a new `ExtractionResult` with structured fields, confidence scores, warnings, and version metadata.
  - `update_document_status(doc_id, status, error=None)`: Appends an audit event to `NoticeAuditEvent` recording status transitions (`extracted`, `failed`) and failure reasons, preventing documents from remaining stuck in `processing`.

---

## 7. JobQueue Integration
- **Standardization**:
  - Eliminated the dual-path execution split where uploads used in-memory FastAPI `BackgroundTasks` (`_dummy_ocr_task`) while reprocessing used `JobQueue`.
  - Both `POST /api/v1/notices/upload-document` and `POST /api/v1/notices/{document_id}/process-ocr` submit to the persistent, database-backed `JobQueue(db)` with job name `"notice.process_document"`.
  - Idempotency keys (`ocr-{doc.id}-v1`) prevent redundant jobs when both endpoints are invoked.
  - Reprocessing (`POST /api/v1/notices/{notice_id}/reprocess`) uses the same persistent `JobQueue(db)` with version 2 (`ocr-{notice.id}-v2`), persisting new extraction records without mutating version 1.

---

## 8. Test Execution & Verification

### Test Results
Executed using `.\backend\.venv\Scripts\python.exe -m pytest`:

| Test File | Tests Run | Result | Notes |
| :--- | :--- | :--- | :--- |
| `backend/tests/test_admin_backend_phase2_ocr_integration.py` | 5 | **5 PASSED** | Worker registration, E2E upload/queue/claim, idempotency/reprocessing, failure/retry, and adapter interfaces |
| `backend/tests/test_admin_backend_phase1_security.py` | 3 | **3 PASSED** | Route prefixes, extraction authorization, public notice isolation |
| `backend/tests/test_phase6_ocr_jobs.py` | 3 | **3 PASSED** | OCR job idempotency, PDF limits, engine retry |
| `backend/tests/test_phase6_storage_jobs.py` | 4 | **4 PASSED** | Orphaned upload cleanup worker jobs |
| `backend/tests/test_phase7_notice_integration.py` | 2 | **2 PASSED** | Router registration, upload/extraction/auth |
| `backend/tests/test_phase7_notices_api.py` | 1 | **1 PASSED** | IDOR, source document signed URL, reprocess, archive |
| `backend/tests/test_phase8_review_publish.py` | 1 | **1 PASSED** | Audit log immutability and notice withdrawal |
| `backend/tests/test_notice_domain.py` | 13 | **13 PASSED** | Domain schema transitions, date parsing, text normalization |
| `backend/tests/test_notice_service_and_events.py` | 6 | **6 PASSED** | Full notice lifecycle, event bus emission, separation of duties |
| **Total Tests** | **38** | **38 PASSED, 0 FAILED** | All tests passed in 18.94s |

### Verification of Production vs. Fake Gemini
- **Automated Tests**: Utilized `FakeProvider` with controlled, deterministic Devanagari OCR payloads to verify pipeline orchestration, database persistence, and retry mechanics without network calls.
- **Production Gemini Verification**: Real production Gemini calls require a valid `GEMINI_API_KEY` environment variable. `GeminiAdapter` initialization and protocol compliance were verified, but live Google GenAI API network calls were **not executed** in automated tests to avoid external network dependency and quota consumption during CI/test runs.

---

## 9. Remaining Limitations & Next Phase Dependencies

### Remaining Limitations
- Live OCR extraction with the external Google Gemini API requires a deployed `GEMINI_API_KEY` secret.
- Full text search indexing over `raw_ocr_text` will be tuned in Phase 3 search integration.

### Next Phase Dependencies (Phase 3)
- **Draft Review & Editing APIs**:
  - Implement endpoints for administrative draft review (`GET /api/v1/notices/drafts`, `GET /api/v1/notices/drafts/{id}`, `PATCH /api/v1/notices/drafts/{id}`).
  - Connect extraction results to draft prefilling.
- **Frontend Coordination**:
  - Inform Person 1 of the finalized `POST /api/v1/notices/upload-document` response contract and `GET /api/v1/notices/{notice_id}/extraction` payload format.
