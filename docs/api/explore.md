# Explore API

## Endpoint
- `GET /api/v1/explore` — Aggregated discovery payload (`Cache-Control: public, max-age=60`).
  - Query params: `ward_number` (optional), `limit` (default 5, max 20).

## Response Sections & Deterministic Ranking
1. `trending_communities`: Public communities ordered by `member_count DESC, created_at DESC, id ASC`.
2. `upcoming_events`: Published public events (`ends_at >= now`) ordered by `going_count DESC, starts_at ASC, id ASC`.
3. `suggested_communities`: Public communities matching `ward_number` (or viewer's ward) first, then `member_count DESC, id ASC`.
4. `government_notices`: Published posts with `source_type='government_notice'` ordered by `created_at DESC, id ASC`.
5. `ranking_metadata`: Documents the deterministic rules applied.

## Notice Card Frontend Contract Example
```json
{
  "id": "post-uuid",
  "author": { "id": null, "name": "WardWise Official / Notice" },
  "content": "Official Ward 4 Water Supply Notice",
  "sourceType": "government_notice",
  "sourceId": "notice-uuid",
  "wardNumber": 4,
  "status": "published"
}
```
