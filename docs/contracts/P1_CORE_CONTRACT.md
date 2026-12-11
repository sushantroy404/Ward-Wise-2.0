# Person 1 Core Backend Contract

> **Owner:** Person 1 (Core Backend & Integration Owner)  
> **Status:** ACTIVE  
> **Target Audience:** Person 2 (Communities/Engagement), Person 3 (AI/Notices), Frontend Developers

---

## 1. Authentication & Users

### Roles
- `citizen`: Default registered resident.
- `ward_official`: Ward-level authority (can verify notices, manage ward pulse).
- `municipality_admin`: Municipality authority.
- `super_admin`: Platform administrator.

### Endpoints
- `POST /api/v1/auth/register`: Register new user with email, username, full_name, password, ward_number, municipality.
- `POST /api/v1/auth/login`: Authenticate with email/username and password. Returns `{ access_token, token_type: "bearer", user }`.
- `GET /api/v1/auth/me`: Get current authenticated user profile.
- `GET /api/v1/users/{user_id}`: Retrieve public user summary.
- `PATCH /api/v1/users/me`: Update profile (avatar, bio, ward, municipality).

---

## 2. Posts & Canonical Feed

### Post Visibility
- `public`: Visible to everyone across national feed and explore.
- `ward`: Scoped to a specific ward and municipality.
- `community`: Scoped to a specific community (FK to community table or community_id reference).

### Endpoints
- `GET /api/v1/feed`: Global & local pulse feed with pagination and filters (`scope`: `all`, `national`, `ward`, `community`; `ward_number`, `municipality`).
- `POST /api/v1/posts`: Create a new post.
- `GET /api/v1/posts/{post_id}`: Retrieve a single post with author, counts, user-specific `is_liked`, `is_saved`.
- `PATCH /api/v1/posts/{post_id}`: Edit post content or media (author or admin only).
- `DELETE /api/v1/posts/{post_id}`: Delete post (author or admin only).

---

## 3. Comments

- `GET /api/v1/posts/{post_id}/comments`: Retrieve paginated comments for a post.
- `POST /api/v1/posts/{post_id}/comments`: Add a comment to a post. Supports optional `parent_id` for nested replies.
- `DELETE /api/v1/comments/{comment_id}`: Delete comment (author or admin).

---

## 4. Reactions (Likes) & Saved Posts

- `POST /api/v1/posts/{post_id}/reactions`: Toggle like on post. Returns `{ is_liked: boolean, like_count: number }`.
- `POST /api/v1/posts/{post_id}/save`: Toggle save/bookmark post. Returns `{ is_saved: boolean }`.
- `GET /api/v1/saved-posts`: Retrieve user's saved posts with pagination.

---

## 5. Shared Storage & Media

- `POST /api/v1/storage/upload`: Upload image or document. Validates file size (up to 10MB) and content type (JPEG, PNG, WebP, PDF). Returns `{ url, filename, size, mime_type }`.
- Static files served locally at `/uploads/...` with configurable CDN URL prefix.

---

## 6. Background Jobs

- Asynchronous task processing using FastAPI `BackgroundTasks` with extensible worker interface for OCR, AI summaries, and email/SMS alerts.
