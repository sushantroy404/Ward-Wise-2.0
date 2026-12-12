# Admin Backend Phase 1 Report

## Summary of Corrections

1. **Router Prefix Fix (`/api/v1/notices`)**
   - Removed the duplicate `prefix="/notices"` from `router = APIRouter(...)` in `backend/app/modules/notices/api.py`, since `backend/app/api/v1/api.py` already mounts `notices.router` at `prefix="/notices"`.
   - Verified via FastAPI `app.openapi()["paths"]` that all notice routes resolve under `/api/v1/notices/...` with zero `/notices/notices` paths.

2. **Extraction Endpoint Authorization (`GET /api/v1/notices/{notice_id}/extraction`)**
   - Replaced `Depends(get_current_user)` with `Depends(require_role(UserRole.WARD_OFFICIAL, UserRole.MUNICIPALITY_ADMIN, UserRole.SUPER_ADMIN))` in `backend/app/modules/notices/api.py`.
   - Citizens (`403 Forbidden`) and unauthenticated callers (`401 Unauthorized`) can no longer access raw OCR text or extraction warnings.

3. **Public Notice Listing Hardening (`GET /api/v1/notices`)**
   - Enforced `GovernmentNotice.status == "published"` unconditionally in `list_notices` (`backend/app/modules/notices/api.py`).
   - Preserved filtering by `ward_number` and `authority` while preventing `draft`, `in_review`, `archived`, and `withdrawn` notices from leaking via query parameters.

4. **Regression Tests & API Contract**
   - Added `backend/tests/test_admin_backend_phase1_security.py`.
   - Created `docs/ADMIN_API_CONTRACT.md` as the source of truth for Person 1.

## Verification
- `pytest backend/tests/test_admin_backend_phase1_security.py backend/tests/test_phase7_notices_api.py -q`: **4 passed**.
