# Unified Search & Suggestions API Specification (Phase 5)

**Owner:** Person 2 (Communities & Engagement)  
**Status:** Implemented & Verified  
**Router Module:** `app.modules.search.api.router`  
**Base Path:** `/search` (Unregistered; ready for mounting into Person 1's central router)

---

## 1. Overview & Architecture

The Search API provides unified cross-domain search and autocomplete suggestions across:
- **Communities:** Filtered by name, description, category, and locality.
- **Events:** Filtered by title, description, venue, and locality.
- **Users:** Federated via Person 1's `UserLookupService` contract (`UserLookupProtocol`).
- **Posts:** Federated via Person 1's canonical `PostService.search_posts` hook.

### Key Guards & Capabilities:
- **Sanitization & Escaping:** Query strings have SQL wildcard characters (`%`, `_`, `\`) properly escaped to prevent LIKE pattern injection and wildcard abuse.
- **Minimum Query Length:** Requires $\ge 2$ characters; returns empty lists or 422 if queries are under the minimum length.
- **Multilingual Support (Nepali Devanagari & English):** Performs Unicode NFC normalization (`unicodedata.normalize('NFC', q)`), ensuring correct collation and matching of Devanagari characters (e.g., नेपाली, धुलिखेल).
- **Visibility Authorization:** Private communities and events are excluded from search results unless the viewer is explicitly an active member or organizer.

---

## 2. Endpoints Reference

### 2.1 Unified Search
`GET /search`
- **Auth:** Optional (`get_optional_user`)
- **Query Params:**
  - `q` (`string`, required): Search keyword (minimum 2 characters).
  - `type` (`string`, default: `"all"`): Scope of search (`all`, `communities`, `events`, `users`, `posts`).
  - `category` (`string`, optional): Category filter (e.g. `civic`).
  - `province` (`string`, optional): Province filter (e.g. `Bagmati`).
  - `limit` (`int`, default: 10, max: 50).
- **Response:** `200 OK`
```json
{
  "query": "धुलिखेल",
  "total_results": 2,
  "communities": [
    {
      "id": "c-dhulikhel",
      "slug": "dhulikhel-samudaya",
      "name": "धुलिखेल समुदाय",
      "description": "धुलिखेल नगरपालिकाका नागरिकहरूको साझा समूह",
      "category": "civic",
      "member_count": 45,
      "location_label": "Dhulikhel",
      "province": "Bagmati",
      "access_type": "public"
    }
  ],
  "events": [
    {
      "id": "e-201",
      "slug": "dhulikhel-health-camp",
      "title": "धुलिखेल स्वास्थ्य शिविर",
      "starts_at": "2026-11-20T08:00:00Z",
      "location": "Dhulikhel Hospital Grounds",
      "category": "health",
      "going_count": 18,
      "capacity": 100
    }
  ],
  "users": [],
  "posts": []
}
```

### 2.2 Autocomplete Suggestions
`GET /search/suggest`
- **Auth:** Optional (`get_optional_user`)
- **Query Params:**
  - `q` (`string`, required): Prefix or query text (minimum 2 characters).
  - `limit` (`int`, default: 8, max: 20).
- **Response:** `200 OK`
```json
{
  "query": "dhu",
  "suggestions": [
    {
      "id": "c-dhulikhel",
      "type": "community",
      "title": "Dhulikhel Citizens",
      "subtitle": "civic • 45 members",
      "url": "/communities/dhulikhel-citizens"
    },
    {
      "id": "e-201",
      "type": "event",
      "title": "Dhulikhel Health Camp",
      "subtitle": "Nov 20, 2026 • 18 attending",
      "url": "/events/dhulikhel-health-camp"
    }
  ]
}
```
