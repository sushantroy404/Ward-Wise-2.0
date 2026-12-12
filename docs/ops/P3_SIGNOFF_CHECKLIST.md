# Person 3 (AI & Government Services) — Phase 12 Sign-Off Checklist

## 1. Gemini Failure & Security Hardening
- [x] Timeout, 429 rate-limit, 5xx provider outage, malformed output, and blocked content handling verified.
- [x] Key absent / key rotation resilience and secret redaction from logs/responses verified.
- [x] Prompt-injection suite tested across posts, notices, and grievances.

## 2. OCR & Document Hardening
- [x] Corrupt, encrypted, oversize, and unsupported files rejected.
- [x] Decompression bomb (ZIP) uploads rejected.
- [x] Concurrent document uploads verified.

## 3. Notice Workflow Hardening
- [x] Unauthorized role access blocked (`403 Forbidden`).
- [x] Illegal state transitions and non-existent draft operations rejected.
- [x] Audit trail completeness and original document immutability preserved.

## 4. Hello Sarkar Privacy & Isolation
- [x] Owner-only access enforced (`403 Forbidden` for non-owners).
- [x] AI opt-in (`opt_in=true`) required before AI suggestions.
- [x] PII stripping (`[REDACTED_PHONE]`, `[REDACTED_EMAIL]`) verified.
- [x] Export and soft-deletion verified; no leakage to search, feed, or notifications.

## 5. Cost & Abuse Controls
- [x] AI usage limits and kill-switch verified.

## 6. Shared-File Requests for Person 1
- `backend/app/api/v1/api.py`: Remove duplicate `/notices` and `/ai` prefixes when mounting `notices.router` and `ai.router` so OpenAPI paths match `docs/api/`.
