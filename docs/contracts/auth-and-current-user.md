# Auth & Current User Contract (v1)

> **Owner:** Person 1 (Core Backend & Integration)  
> **Status:** Final v1 (`p1/phase2-auth-integration`)  
> **Consumers:** Person 2 (Communities / Engagement), Person 3 (AI / Government Services), Frontend

---

## 1. Authentication Mechanism

- **Scheme:** Bearer JWT (`Authorization: Bearer <access_token>`)
- **Password Hashing:** `passlib` (`bcrypt`) via `backend.app.core.security`
- **Access Token Claims:** `sub` (`user.id`), `role` (`UserRole`), `username`, `tv` (`user.token_version`), `iat`, `exp`
- **Refresh Token:**
  - Persisted as SHA-256 hash in `refresh_tokens` (`jti`, `user_id`, `expires_at`, `revoked_at`, `replaced_by_jti`).
  - Rotated on every `POST /api/v1/auth/refresh`. Reusing a revoked refresh token revokes all active refresh tokens for that user.

---

## 2. Auth & User Endpoints (`/api/v1`)

| Method | Path | Auth | Rate Limited | Notes |
| --- | --- | --- | --- | --- |
| `POST` | `/api/v1/auth/register` | Public | Yes | Creates active `CITIZEN`, returns `Token` (`access_token`, `refresh_token`, `user`) |
| `POST` | `/api/v1/auth/login` | Public | Yes | Authenticates by email or username; returns `Token` |
| `GET` | `/api/v1/auth/me` | `get_current_user` | No | Returns `UserResponse` |
| `POST` | `/api/v1/auth/refresh` | Public (refresh token) | Yes | Rotates refresh token; returns `TokenPair` |
| `POST` | `/api/v1/auth/logout` | Public (refresh token) | No | Revokes refresh token; idempotent `200` |
| `POST` | `/api/v1/auth/password-reset/request` | Public | Yes | Always returns `200` generic message |
| `POST` | `/api/v1/auth/password-reset/confirm` | Public (reset token) | Yes | Updates password, bumps `token_version`, revokes refresh tokens |
| `GET` | `/api/v1/users/me` | `get_current_user` | No | Returns `UserResponse` |
| `PATCH` | `/api/v1/users/me` | `get_current_user` | No | Updates profile fields including `language_preference` (`en`/`ne`) |
| `GET` | `/api/v1/users/{user_id}` | Public | No | Returns `UserSummary` |
| `PATCH` | `/api/v1/users/{user_id}/status` | `require_permission("users:moderate")` | No | Activates/suspends user; suspension bumps `token_version` & revokes refresh tokens |
| `PATCH` | `/api/v1/users/{user_id}/role` | `require_role(UserRole.SUPER_ADMIN)` | No | Updates `UserRole` & bumps `token_version` |

---

## 3. FastAPI Dependencies (`backend.app.core.dependencies`)

- `get_current_user_optional() -> Optional[User]`
- `get_current_user() -> User` (enforces authenticated, active user and `token_version` match)
- `get_current_active_user() -> User` (explicit active-user guard)
- `require_role(*allowed_roles: UserRole)`
- `require_permission(permission: str, resource_loader=None)`

---

## 4. Shared Pytest Fixtures (`backend/tests/conftest.py`)

- `make_user(...) -> User`
- `make_role_user(role: UserRole, ...) -> User`
- `make_admin(...) -> User`
- `auth_headers(user: User) -> dict[str, str]`
