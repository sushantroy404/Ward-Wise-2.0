# Communities & Memberships API Specification (Phase 4)

**Owner:** Person 2 (Communities & Engagement)  
**Status:** Implemented & Verified  
**Router Module:** `app.modules.communities.api.router`  
**Base Path:** `/communities` (Unregistered; ready for mounting into Person 1's central `api_v1_router`)

---

## 1. Overview & Architecture

The Communities and Memberships API provides a localized civic engagement hub for WardWise. It manages community lifecycles, role-based memberships, moderation queues, community rules, and community feeds.

### Core Architecture Principles:
- **Canonical Post Delegation:** Strictly **no** duplicate post database table is created. Posts within a community feed delegate to Person 1's canonical `PostService` using `source_type='community'` and `source_id=community_id`.
- **Pure Role & Permission Enforcement:** All mutating actions are verified through the `CommunityPermissionProvider` adhering to Person 1's permissions contract (`community:owner`, `community:admin`, `community:moderate`, `community:participate`).
- **Domain Event Bus Emission:** Lifecycle state changes emit asynchronous events via `DomainEventBus` for Person 2's notification dispatcher and search indexing.
- **Envelope Standard:** All responses adhere to the standard JSON envelope: `StandardResponse[T]` (`data`, `meta`, `error`).

---

## 2. Authentication & Headers

| Header | Type | Description |
|---|---|---|
| `X-User-Id` | `string` | Unique identifier of the authenticated user (e.g. `u-123`). In production, supplied via Person 1's JWT Bearer token. |
| `X-User-Name` | `string` (Optional) | Display name of the user. |
| `X-User-Ward` | `string` (Optional) | Ward locality (e.g. `Dhulikhel Ward 4`). |
| `X-User-Role` | `string` (Optional) | Global system role (`citizen`, `official`, `admin`). |

---

## 3. Standard Response Envelope & Error Codes

### Standard Response Structure:
```json
{
  "data": { ... },
  "meta": {
    "count": 1,
    "limit": 50,
    "offset": 0
  },
  "error": null
}
```

### HTTP Error Codes:
- `400 Bad Request`: Payload validation errors, invalid role names, invalid state transitions, or sole-owner leave/demote violations.
- `401 Unauthorized`: Missing required authentication credentials.
- `403 Forbidden`: Insufficient domain permissions, banned user access attempt, or non-member leakage guard on private communities.
- `404 Not Found`: Target community, membership, rule, or report does not exist.

---

## 4. Endpoints Reference

### 4.1 Community Discovery & Lifecycle

#### `GET /communities`
List and discover communities with flexible filtering and search.
- **Auth:** Optional
- **Query Parameters:**
  - `q` (`string`, optional): Search query matching name or description.
  - `category` (`string`, optional): Filter by category (`civic`, `neighborhood`, `heritage`, `environment`, `youth`).
  - `province` (`string`, optional): Filter by province.
  - `trending` (`bool`, default `false`): Sort by highest daily post activity (`posts_per_day DESC`).
  - `ward_label` (`string`, optional): Filter by local ward label.
  - `limit` (`int`, default `50`): Max records to return.
  - `offset` (`int`, default `0`): Pagination offset.
- **Response 200 OK:**
```json
{
  "data": [
    {
      "id": "c-9f82b4a1",
      "slug": "dhulikhel-ward-4-civic-forum",
      "name": "Dhulikhel Ward 4 Civic Forum",
      "description": "Civic discussions and municipal notices for Ward 4.",
      "category": "civic",
      "cover_image_url": "https://images.wardwise.np/covers/ward4.jpg",
      "location_label": "Dhulikhel Ward 4",
      "province": "Bagmati Province",
      "access_type": "public",
      "member_count": 142,
      "posts_per_day": 4.5,
      "created_by_user_id": "u-admin-1",
      "created_at": "2026-12-10T10:00:00Z",
      "updated_at": "2026-12-10T10:00:00Z",
      "viewer_role": "member",
      "viewer_status": "active"
    }
  ],
  "meta": { "count": 1, "limit": 50, "offset": 0 }
}
```

#### `POST /communities`
Create a new civic community. The creator is automatically added as an active **Owner**.
- **Auth:** Required (`AuthenticatedUser`)
- **Request Body:**
```json
{
  "name": "Panauti Heritage Society",
  "description": "Preserving historical temples and Newari culture",
  "category": "heritage",
  "province": "Bagmati Province",
  "location_label": "Panauti Ward 1",
  "access_type": "public",
  "cover_image_url": "https://images.wardwise.np/panauti.jpg",
  "rules": [
    { "title": "Respect Culture", "description": "Respect sacred sites and local customs" },
    { "title": "No Spam", "description": "Keep discussions on-topic" }
  ]
}
```
- **Response 201 Created:** Returns `CommunityResponse`.
- **Domain Event:** Emits `community.created`.

#### `GET /communities/{slug_or_id}`
Get details for a specific community.
- **Auth:** Optional (if private, non-members and banned users receive `403 Forbidden`).
- **Response 200 OK:** Returns `CommunityResponse` including `viewer_role` and `viewer_status`.

#### `PATCH /communities/{slug_or_id}`
Update community metadata.
- **Auth:** Required (`community:admin` or `community:owner`).
- **Request Body:**
```json
{
  "name": "Updated Community Name",
  "description": "Updated community description."
}
```
- **Response 200 OK:** Returns updated `CommunityResponse`.

#### `PUT /communities/{slug_or_id}/visibility`
Update access type (`public`, `private`, `restricted`).
- **Auth:** Required (`community:admin` or `community:owner`).
- **Request Body:**
```json
{
  "access_type": "restricted"
}
```
- **Response 200 OK:** Returns updated `CommunityResponse`.

#### `DELETE /communities/{slug_or_id}`
Archive a community.
- **Auth:** Required (`community:owner`).
- **Response 200 OK:** `{"data": {"archived": true}}`

---

### 4.2 Membership & Role Management

#### `GET /communities/{slug_or_id}/members`
List members of a community.
- **Auth:** Required for private communities.
- **Query Parameters:** `role` (optional), `status` (default `active`), `limit`, `offset`.
- **Response 200 OK:** Returns `list[CommunityMembershipResponse]`.

#### `POST /communities/{slug_or_id}/join`
Join a community.
- **Behavior:** Public communities activate immediately; private/restricted communities place membership into `pending` state.
- **Response 200 OK / 202 Accepted:** Returns `CommunityMembershipResponse`.
- **Domain Event:** Emits `community.joined` (public) or `community.join_requested` (private).

#### `POST /communities/{slug_or_id}/request-join`
Explicit request-to-join endpoint for private or restricted communities.
- **Response 202 Accepted:** Returns `CommunityMembershipResponse` with `status: "pending"`.
- **Domain Event:** Emits `community.join_requested`.

#### `POST /communities/{slug_or_id}/approve/{user_id}`
Approve a pending membership request.
- **Auth:** Required (`community:moderate`).
- **Response 200 OK:** Returns `CommunityMembershipResponse` with `status: "active"`.
- **Domain Event:** Emits `community.join_approved`.

#### `POST /communities/{slug_or_id}/reject/{user_id}`
Reject a pending membership request.
- **Auth:** Required (`community:moderate`).
- **Response 200 OK:** Returns `CommunityMembershipResponse` with `status: "left"`.

#### `POST /communities/{slug_or_id}/leave`
Leave a community.
- **Sole-Owner Guard:** If the user is the only active owner, returns `400 Bad Request` ("Last owner cannot leave without transferring ownership.").
- **Response 200 OK:** Returns `CommunityMembershipResponse` with `status: "left"`.

#### `POST /communities/{slug_or_id}/invite`
Invite a user to the community.
- **Auth:** Required (`community:participate` or `community:admin`).
- **Request Body:**
```json
{
  "user_id": "u-invited-user",
  "user_name": "Sita Sharma",
  "role": "member"
}
```
- **Response 201 Created:** Returns `CommunityMembershipResponse`.

#### `POST /communities/{slug_or_id}/role/{user_id}`
Change a member's role (`owner`, `admin`, `moderator`, `member`).
- **Auth:** Changing to/from `owner` requires `community:owner`; changing between `admin`, `moderator`, `member` requires `community:admin`.
- **Last-Owner Guard:** Demoting the last active owner returns `400 Bad Request`.
- **Request Body:**
```json
{
  "role": "moderator"
}
```
- **Response 200 OK:** Returns `CommunityMembershipResponse`.
- **Domain Event:** Emits `community.role_changed`.

#### `POST /communities/{slug_or_id}/transfer-ownership`
Safely transfer ownership to another active member. The caller is demoted to `admin`.
- **Auth:** Required (`community:owner`).
- **Request Body:**
```json
{
  "new_owner_user_id": "u-successor"
}
```
- **Response 200 OK:** Returns `CommunityMembershipResponse` for the new owner.
- **Domain Event:** Emits `community.role_changed`.

#### `POST /communities/{slug_or_id}/ban/{user_id}`
Ban a member from the community. Decrements community `member_count`. Owners cannot be banned.
- **Auth:** Required (`community:moderate`).
- **Response 200 OK:** Returns `CommunityMembershipResponse` with `status: "banned"`.
- **Domain Event:** Emits `community.banned`.

#### `POST /communities/{slug_or_id}/unban/{user_id}`
Unban a member, returning them to active status.
- **Auth:** Required (`community:moderate`).
- **Response 200 OK:** Returns `CommunityMembershipResponse` with `status: "active"`.

---

### 4.3 Community Rules

#### `GET /communities/{slug_or_id}/rules`
List all guidelines and rules for the community.
- **Response 200 OK:** Returns `list[CommunityRuleResponse]`.

#### `POST /communities/{slug_or_id}/rules`
Add a new rule.
- **Auth:** Required (`community:admin`).
- **Request Body:**
```json
{
  "title": "Constructive Discourse",
  "description": "Keep feedback constructive and respectful."
}
```
- **Response 201 Created:** Returns `CommunityRuleResponse`.

#### `PATCH /communities/{slug_or_id}/rules/{rule_id}`
Update an existing rule.
- **Auth:** Required (`community:admin`).
- **Request Body:**
```json
{
  "title": "Constructive & Polite Discourse",
  "position": 1
}
```
- **Response 200 OK:** Returns updated `CommunityRuleResponse`.

#### `DELETE /communities/{slug_or_id}/rules/{rule_id}`
Delete a community rule.
- **Auth:** Required (`community:admin`).
- **Response 200 OK:** `{"data": {"deleted": true}}`

---

### 4.4 Moderation & Citizen Reports

#### `POST /communities/{slug_or_id}/reports`
Submit a moderation report against a post, comment, user, or announcement.
- **Auth:** Required (`community:participate`).
- **Request Body:**
```json
{
  "target_type": "post",
  "target_id": "post-9981",
  "reason": "Violates hate speech and community advertising guidelines."
}
```
- **Response 201 Created:** Returns `CommunityReportResponse`.

#### `GET /communities/{slug_or_id}/reports`
View open moderation queue reports.
- **Auth:** Required (`community:moderate`).
- **Response 200 OK:** Returns `list[CommunityReportResponse]`.

#### `PATCH /communities/{slug_or_id}/reports/{report_id}`
Resolve or dismiss a moderation report.
- **Auth:** Required (`community:moderate`).
- **Request Body:**
```json
{
  "status": "resolved",
  "resolution_note": "Post reviewed and removed from feed."
}
```
- **Response 200 OK:** Returns updated `CommunityReportResponse`.

#### `GET /communities/{slug_or_id}/moderation-log`
Retrieve audit trail of moderation actions.
- **Auth:** Required (`community:moderate`).
- **Response 200 OK:** Returns `list[CommunityModerationActionResponse]`.

#### `DELETE /communities/{slug_or_id}/posts/{post_id}`
Remove an offending post from the community feed.
- **Integration:** Calls Person 1's canonical `PostService.remove_post_from_community(community_id, post_id, moderator_id, reason)` and records an entry in `community_moderation_actions`.
- **Auth:** Required (`community:moderate`).
- **Response 200 OK:** `{"data": {"removed": true}}`
- **Domain Event:** Emits `community.post_removed`.

---

### 4.5 Community Feed Integration (Canonical PostService)

#### `GET /communities/{slug_or_id}/feed`
Retrieve the feed of posts for this community.
- **Contract Integration:** Calls `PostService.list_posts_by_source('community', community.id, cursor, viewer)`.
- **Strict Leakage Protection:** Private or restricted feeds return `403 Forbidden` if the viewer is not an active member.
- **Response 200 OK:** Returns `list[CanonicalPostDTO]`.

#### `POST /communities/{slug_or_id}/feed`
Publish a post directly to the community feed.
- **Contract Integration:** Calls `PostService.create_post(source_type='community', source_id=community.id, author=user, content=..., visibility='community')`.
- **Auth:** Required (`community:participate`).
- **Request Body:**
```json
{
  "content": "Join us this Saturday for the Ward 4 Cleanliness Drive at the community hall!",
  "location_label": "Ward 4 Community Hall",
  "media_url": "https://storage.wardwise.np/uploads/drive-poster.png"
}
```
- **Response 201 Created:** Returns created `CanonicalPostDTO`.

---

## 5. Domain Event Bus Specification

The module emits events through `DomainEventBus.publish(event_name, actor_id, payload)`:

| Event Name | Actor ID | Payload Schema |
|---|---|---|
| `community.created` | Creator user ID | `{"community_id": str, "slug": str, "name": str}` |
| `community.joined` | Joining user ID | `{"community_id": str, "user_id": str, "user_name": str}` |
| `community.join_requested` | Requesting user ID | `{"community_id": str, "user_id": str, "user_name": str}` |
| `community.join_approved` | Moderator user ID | `{"community_id": str, "target_user_id": str, "target_user_name": str}` |
| `community.role_changed` | Admin/Owner user ID | `{"community_id": str, "target_user_id": str, "old_role": str, "new_role": str}` |
| `community.banned` | Moderator user ID | `{"community_id": str, "target_user_id": str}` |
| `community.post_removed` | Moderator user ID | `{"community_id": str, "post_id": str, "reason": str}` |
