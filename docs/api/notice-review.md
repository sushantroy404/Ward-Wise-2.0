# Notice Drafting, Human Review, Publication & Audit API

## Workflow & Invariants
- **Never auto-publish**: Every AI-assisted draft is a suggestion only and must be human-confirmed.
- **Drafting**: `NoticeDraft` supports bilingual titles (`title_nepali`, `title_english`), summary, body, category, deadlines, tags, and ward targeting.
- **Review**: `submit_for_review` → `ReviewDecision` (`approve`, `reject`, `request_changes` with reason). Optional separation of duties prevents reviewers from approving their own uploads.
- **Publication**: Only an approved draft can be published by an authorized publisher via `PostService.create_post(source_type='government_notice', ...)` with idempotency.
- **Withdrawal**: `POST /api/v1/notices/{id}/withdraw` hides the canonical feed post (`status='removed'`) while preserving all audit history.
- **Audit**: `GET /api/v1/notices/{id}/audit` exposes the append-only audit trail (no delete endpoint).
