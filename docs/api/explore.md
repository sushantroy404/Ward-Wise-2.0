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
      "id": "notice-tax-rebate-2026",
      "title": "Property Tax Rebate Application Cutoff",
      "content": "Citizens of Ward 4 eligible for senior citizen and early payment rebates must submit their verification documents before the deadline.",
      "author_name": "Dhulikhel Municipality Ward 4",
      "location_label": "Ward 4",
      "created_at": "2026-10-01T08:00:00Z",
      "media_url": "https://storage.wardwise.gov.np/notices/tax-rebate.pdf",
      "reference_number": "WW-W4-2026-089",
      "priority": "urgent",
      "category": "taxation",
      "expiry_date": "2026-10-04T17:00:00Z",
      "ward_number": 4,
      "department": "Revenue & Citizen Services"
    }
  ],
  "last_updated": "2026-10-01T10:00:00Z",
  "etag": "\"a1b2c3d4e5f67890\""
}
```

---

## 4. Frontend Contract: Notice Cards in Explore Feed

The Explore feed's `government_notices` section is designed for responsive citizen notice cards (e.g. `NoticeCard.tsx` / `CivicBanner.vue`).

### 4.1 TypeScript Interface

```typescript
export interface GovernmentNoticeItem {
  id: string;                         // Canonical Notice/Post ID (e.g. 'notice-tax-rebate-2026')
  title: string;                      // Official civic notice title
  content: string;                    // Notice summary or full markdown content
  author_name: string;                // Issuing authority or ward official
  location_label?: string | null;     // Ward or municipality scope (e.g. 'Ward 4')
  created_at?: string | null;         // Publication timestamp (ISO 8601)
  media_url?: string | null;          // Optional official document attachment or poster URL
  reference_number?: string | null;   // Official government gazette reference number
  priority: 'normal' | 'important' | 'urgent'; // Visual badge indicator (red for urgent, amber for important)
  category: string;                   // Notice classification ('infrastructure', 'taxation', 'health')
  expiry_date?: string | null;        // Cutoff deadline (ISO 8601) used for countdown timers
  ward_number?: number | null;        // Numerical ward indicator
  department?: string | null;         // Municipal department (e.g. 'Revenue & Citizen Services')
}
```

### 4.2 Ranking Formulation for Notice Section
Notices in the Explore feed are ranked deterministically according to:
1. **Recency**: Standard decay over 30 days (`recency_score = max(0, 100 - (days_old * 3.33))`).
2. **Deadline Proximity Boost**:
   - Imminent deadline (within 3 days): $+50.0 \dots +80.0$ points boost.
   - Approaching deadline (4–7 days): $+30.0 \dots +45.0$ points boost.
   - Normal future deadline (8–14 days): $+10.0$ points boost.
   - Expired notices ($\text{expiry} < \text{now}$): $-1000.0$ penalty (pushed to end or omitted).
3. **Priority Weight**:
   - `urgent`: $+30.0$ points.
   - `important`: $+15.0$ points.
   - `normal`: $+0.0$ points.

### 4.3 Draft and Withdrawal Protection
- Notices with `visibility == 'draft'` or `meta.status == 'draft'` are **strictly never returned**.
- Notices with `meta.status == 'withdrawn'` or `visibility == 'withdrawn'` are **immediately purged from Explore**.
