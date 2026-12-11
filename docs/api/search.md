# Search API

## Endpoints
- `GET /api/v1/search` — Unified search across communities, events, users, and posts.
  - Query params: `q` (min length 2), `ward` (optional), `type` (`community`, `event`, `user`, `post`), `limit` (default 10, max 50).
  - Security: Escapes SQL `LIKE` wildcards (`%`, `_`, `\`) and enforces visibility (private communities and non-public posts are filtered out for unauthorized viewers).
- `GET /api/v1/search/suggest` — Fast typeahead suggestions (`q` min length 2, `limit` default 5).
