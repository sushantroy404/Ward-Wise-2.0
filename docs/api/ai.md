# Gemini AI Capabilities API

## Endpoints
- `POST /api/v1/ai/posts/{post_id}/insights` — Returns `PostInsightResponse` (`summary`, `key_points`, `claims_to_verify`, `language`, `civic_tags`, `ai_disclaimer`). Content is fetched strictly via `ContentAccessService` (403 if unauthorized).
- `POST /api/v1/ai/qa` — Contextual Q&A (`context_type`, `context_id`, `question`) grounded in accessible content, returning `ContextualQAResponse` with `sources`, `insufficient_context`, and `ai_disclaimer`.

## Error Codes
- `403 FORBIDDEN`: Viewer cannot access private community/post content.
- `429 RATE_LIMITED`: User or feature quota exceeded.
- `503 AI_UNAVAILABLE`: AI kill switch active or provider outage.
