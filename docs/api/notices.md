# Government Notices & OCR API

## Endpoints
- `GET /api/v1/notices` — List notices (`status`, `ward_number`, `authority`, `limit`, `offset`).
- `GET /api/v1/notices/{id}` — Get notice details.
- `GET /api/v1/notices/{id}/document` — Get authorized signed URL for the immutable original document (`notice_editor`, `notice_reviewer`, `notice_publisher`, or admin only).
- `GET /api/v1/notices/{id}/extraction` — Get latest OCR extraction result (text per page, fields, confidence, warnings).
- `POST /api/v1/notices/{id}/reprocess` — Re-enqueue OCR extraction for a new version without mutating the original document.
- `DELETE /api/v1/notices/{id}` — Soft-archive a notice.
