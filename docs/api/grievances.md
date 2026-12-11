# Hello Sarkar Grievance Preparation API

- `POST /api/v1/hello-sarkar` — Create a grievance draft.
- `GET /api/v1/hello-sarkar/{id}` — Get grievance (owner-only).
- `PUT /api/v1/hello-sarkar/{id}` — Update grievance fields.
- `GET /api/v1/hello-sarkar/{id}/export` — Export formatted grievance text.
- `POST /api/v1/hello-sarkar/{id}/ai-suggest` — Optional AI wording (`opt_in=true` required; PII stripped by default).
- `POST /api/v1/hello-sarkar/{id}/mark-submitted` — Record user's external submission reference number.
- `DELETE /api/v1/hello-sarkar/{id}` — Soft-delete grievance.
