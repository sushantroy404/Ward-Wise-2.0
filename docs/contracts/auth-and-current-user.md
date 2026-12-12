# Auth & Current User Contract (v1)

> **Owner:** Person 1 (Core Backend & Integration)  
> **Status:** Final v1 (`p1/phase2-auth`)  
> **Consumers:** Person 2 (Communities / Engagement), Person 3 (AI / Government Services), Frontend

---

## 1. Authentication Mechanism

- **Scheme:** Bearer JWT (`Authorization: Bearer <access_token>`)
- **Password Hashing:** Argon2id (`argon2-cffi`)
- **Access Token Claims:**
  - `sub`: `str(user.id)` (UUID)
  - `role`: platform role string
  - `tv`: `user.token_version` (integer; incremented on password reset, suspension, or role change)
  - `type`: `"access"`
  - `jti`, `iat`, `exp` (default 30 minutes)
- **Refresh Token:**
  - Persisted as SHA-256 hash in `refresh_tokens` (`jti`, `user_id`, `expires_at`, `revoked_at`, `replaced_by_jti`).
  - Rotated on every `POST /api/v1/auth/refresh`. Reusing a revoked refresh token revokes all active refresh tokens for that user.

---

## 2. Auth & User Endpoints (`/api/v1`)

| Method | Path | Auth | Rate Limited | Notes |
| --- | --- | --- | --- | --- |
| `POST` | `/api/v1/auth/signup` | Public | Yes | Creates active `"user"`, returns `AuthResponse` (`201`) |
| `POST` | `/api/v1/auth/login` | Public | Yes | Generic `401` on bad credentials; `403` if suspended |
| `POST` | `/api/v1/auth/refresh` | Public (refresh token) | Yes | Rotates refresh token; returns `TokenPair` |
| `POST` | `/api/v1/auth/logout` | Public (refresh token) | No | Revokes refresh token; idempotent `200` |
| `POST` | `/api/v1/auth/password-reset/request` | Public | Yes | Always returns `200` generic message |
| `POST` | `/api/v1/auth/password-reset/confirm` | Public (reset token) | Yes | Updates password, bumps `token_version`, revokes refresh tokens |
| `GET` | `/api/v1/users/me` | `get_current_active_user` | No | Returns `UserRead` |
| `PATCH` | `/api/v1/users/me` | `get_current_active_user` | No | Updates `display_name`, `ward`, `municipality`, `language_preference`, `avatar_url` |
| `GET` | `/api/v1/users/{user_id}` | Self or `users:read` | No | Returns `403` on IDOR attempts |
| `PATCH` | `/api/v1/users/{user_id}` | Self or `users:write` | No | Returns `403` on IDOR attempts |
| `PATCH` | `/api/v1/users/{user_id}/status` | `require_permission("users:moderate")` | No | Sets `"active"` or `"suspended"`; suspension bumps `token_version` & revokes refresh tokens |
| `PATCH` | `/api/v1/users/{user_id}/role` | `require_role(PlatformRole.SUPER_ADMIN)` | No | Updates platform `role` & bumps `token_version` |

---

## 3. FastAPI Dependencies (`app.api.deps`)

- `get_current_user() -> User`
  - Validates Bearer JWT (`type == "access"`), `sub`, and `tv == user.token_version`.
  - Raises `401 Unauthorized` on missing/expired/invalid/revoked tokens.
- `get_current_active_user(current_user = Depends(get_current_user)) -> User`
  - Raises `403 Forbidden` (`"Account is suspended"`) if `user.status != "active"`.
  - **All standard authenticated endpoints in P2/P3 must depend on `get_current_active_user`.**

---

## 4. User Model Fields (`app.models.user.User`)

- `id: UUID`
- `email: str` (unique, normalized lowercase)
- `phone: str | None` (unique)
- `display_name: str`
- `ward: str | None`
- `municipality: str | None`
- `language_preference: "en" | "ne"` (default `"en"`)
- `avatar_url: str | None`
- `status: "active" | "suspended"` (default `"active"`)
- `role: str` (default `"user"`)
- `email_verified: bool`, `phone_verified: bool`
- `token_version: int` (default `1`)
- `created_at`, `updated_at` (UTC)

---

## 5. Shared Pytest Fixtures (`backend/tests/conftest.py`)

Available to P1, P2, and P3 test suites:
- `db_session`: isolated SQLite session
- `client`: `TestClient` with `get_db` overridden
- `make_user(...) -> User`
- `make_role_user(role, ...) -> User`
- `make_admin(...) -> User`
- `auth_headers(user) -> dict[str, str]`
