# Explore & Discovery API Specification (Phase 5)

**Owner:** Person 2 (Communities & Engagement)  
**Status:** Implemented & Verified  
**Router Module:** `app.modules.explore.api.router`  
**Base Path:** `/explore` (Unregistered; ready for mounting into Person 1's central router)

---

## 1. Overview & Architecture

The Explore API provides an aggregated, personalized discovery feed designed for citizen engagement. It unites:
1. **Trending Communities:** Deterministically scored by post activity velocity and active member count.
2. **Upcoming Events:** Sorted by start time and confirmed attendance.
3. **Suggested Communities:** Tailored to the citizen's home ward or province.
4. **Official Government Notices:** Pulled directly from Person 1's canonical `PostService` using `source_type='government_notice'` without coupling to unfinished notice code.

### Caching and Performance
- Emits standard `Cache-Control: public, max-age=60` headers.
- Generates a deterministic `ETag` computed from the top items in each category.

---

## 2. Deterministic Ranking Formulation

### 2.1 Trending Communities Ranking
Trending communities are ranked according to the formula:
$$\text{trending\_score} = (\text{posts\_per\_day} \times 2.0) + \text{member\_count}$$

**Tie-breaking order (deterministic):**
1. `trending_score` (Descending)
2. `member_count` (Descending)
3. `created_at` (Descending)
4. `id` (Ascending)

Only communities with `access_type != 'private'` are included in public Explore feeds.

### 2.2 Upcoming Events Ranking
Upcoming events are filtered by `ends_at >= now()` and `visibility != 'private'`.

**Tie-breaking order (deterministic):**
1. `starts_at` (Ascending — nearest upcoming first)
2. `going_count` (Descending — highest attendance first)
3. `id` (Ascending)

### 2.3 Community Suggestions (Ward/Province Relevance)
- Prioritizes communities whose `location_label` matches the authenticated citizen's ward (e.g. `"Ward 4"`).
- Fallback: Communities matching the citizen's province (e.g. `"Bagmati"`).
- Fallback: Highest-membership public communities.

---

## 3. Endpoints Reference

### 3.1 Get Explore Discovery Feed
`GET /explore`
- **Auth:** Optional (`get_optional_user`)
- **Query Params:**
  - `category` (`string`, optional): Filter communities/events by category (e.g. `civic`, `health`, `youth`).
  - `province` (`string`, optional): Filter items by province (e.g. `Bagmati`).
  - `limit` (`int`, default: 10, max: 50): Number of items per section.
- **Response Headers:**
  - `Cache-Control`: `public, max-age=60`
  - `ETag`: `"<md5-hex-fingerprint>"`
- **Response:** `200 OK`
```json
{
  "trending_communities": [
    {
      "id": "c-high",
      "slug": "community-high",
      "name": "High Activity Community",
      "category": "civic",
      "member_count": 50,
      "posts_per_day": 5.0,
      "trending_score": 60.0,
      "location_label": "Ward 4",
      "province": "Bagmati",
      "avatar_url": null,
      "banner_url": null
    }
  ],
  "upcoming_events": [
    {
      "id": "e-101",
      "slug": "ward-clean-up-drive",
      "title": "Ward Clean-up Drive",
      "category": "civic",
      "starts_at": "2026-10-01T09:00:00Z",
      "date_iso": "2026-10-01",
      "start_time": "09:00",
      "location": "Ward 4 Office Grounds",
      "venue": "Main Courtyard",
      "location_label": "Ward 4",
      "going_count": 32,
      "capacity": 50,
      "cover_image_url": ""
    }
  ],
  "suggested_communities": [
    {
      "id": "c-high",
      "slug": "community-high",
      "name": "High Activity Community",
      "description": "Engaging community for Ward 4 residents.",
      "category": "civic",
      "member_count": 50,
      "location_label": "Ward 4",
      "match_reason": "Active in Ward 4"
    }
  ],
  "government_notices": [
    {
      "id": "gov-notice-1",
      "title": "Notice from Ward 4 Municipality",
      "content": "Road maintenance scheduled for Saturday.",
      "author_name": "Ward 4 Municipality",
      "location_label": "Ward 4",
      "created_at": "2026-10-01T08:00:00Z",
      "media_url": null
    }
  ],
  "etag": "\"a1b2c3d4e5f67890\""
}
```
