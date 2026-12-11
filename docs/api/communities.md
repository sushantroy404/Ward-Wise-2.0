# Communities and Memberships API Specification (Phase 4)

> **Module:** `backend.app.modules.communities.api`  
> **Prefix:** `/communities`  
> **Auth:** Bearer JWT token (`CurrentUser` via `get_current_user` dependency).

All responses follow the canonical `ResponseEnvelope[T]` or `CursorPaginatedResponse[T]` standard envelope format.

---

## 1. Discovery & Community CRUD

### 1.1 List / Search Communities
- **Method:** `GET /communities/`
- **Query Parameters:**
  - `query` (optional string): Case-insensitive match on name or description.
  - `category` (optional enum): `civic`, `local`, `education`, `technology`, `culture`, `environment`.
  - `ward_number` (optional integer): Filter communities by ward.
  - `trending` (optional boolean): Sort by active member count descending.
  - `cursor` (optional string): Pagination cursor.
  - `limit` (optional integer, default 20, max 100).
- **Visibility:** Public and restricted communities are discoverable by everyone. Private communities are only visible to their members or administrators.
- **Response:**
```json
{
  "data": [
    {
      "id": "c1f72a4d-b6a3-488f-9a10-21a4f009b111",
      "name": "Ward 4 Civic Technologists",
      "slug": "ward-4-civic-technologists",
      "description": "Collaborative civic tech and open data community.",
      "category": "technology",
      "visibility": "public",
      "province": "Bagmati Province",
      "location_label": "Dhulikhel, Ward 4",
      "ward_number": 4,
      "member_count": 42,
      "creator_id": "u001-uuid",
      "created_at": "2026-12-12T01:00:00Z",
      "updated_at": "2026-12-12T01:00:00Z"
    }
  ],
  "next_cursor": null,
  "has_more": false,
  "total": 1
}
```

### 1.2 Create Community
- **Method:** `POST /communities/`
- **Permissions:** Any authenticated user.
- **Request Body:**
```json
{
  "name": "Dhulikhel Youth Council",
  "description": "Youth empowerment, volunteerism, and civic events.",
  "category": "civic",
  "visibility": "public",
  "province": "Bagmati Province",
  "location_label": "Dhulikhel",
  "ward_number": 4,
  "rules": [
    {
      "title": "Respectful Dialogue",
      "description": "Keep discussions constructive and respectful.",
      "order": 1
    }
  ]
}
```
- **Response:** Status `201 Created` returning the created community. Creator automatically becomes `owner`.
- **Event Emitted:** `community.created`

### 1.3 Get Community Details
- **Method:** `GET /communities/{community_id}`
- **Permissions:** Public/restricted visible to all; private requires membership or administrative role.

### 1.4 Update Community
- **Method:** `PUT /communities/{community_id}`
- **Permissions:** Community `owner` or `admin`, or municipality staff.
- **Request Body:** Partial update of `name`, `description`, `category`, `cover_image_url`, `location_label`, `ward_number`.

### 1.5 Update Community Visibility
- **Method:** `PUT /communities/{community_id}/visibility`
- **Permissions:** Community `owner` or system administrator.
- **Request Body:**
```json
{
  "visibility": "private"
}
```

### 1.6 Delete / Archive Community
- **Method:** `DELETE /communities/{community_id}`
- **Permissions:** Community `owner` or `SUPER_ADMIN`.
- **Response:** Status `204 No Content`.

---

## 2. Memberships & Roles

### 2.1 List Members
- **Method:** `GET /communities/{community_id}/members`
- **Query Parameters:** `role` (`owner`, `admin`, `moderator`, `member`), `status` (`pending`, `active`, `banned`, `left`), `skip`, `limit`.

### 2.2 Join / Request to Join
- **Method:** `POST /communities/{community_id}/join`
- **Behavior:**
  - If community is `public`, status is immediately `active`. Event: `community.joined`.
  - If community is `private` or `restricted`, status is `pending`. Event: `community.join_requested`.

### 2.3 Approve / Reject Join Request
- **Method:** `POST /communities/{community_id}/members/{user_id}/approve`
- **Method:** `POST /communities/{community_id}/members/{user_id}/reject`
- **Permissions:** Community `owner`, `admin`, or `moderator`.
- **Event Emitted:** `community.join_approved` on approval.

### 2.4 Invite Member
- **Method:** `POST /communities/{community_id}/invite`
- **Permissions:** Community `owner` or `admin`.
- **Request Body:**
```json
{
  "user_id": "target-user-uuid"
}
```

### 2.5 Leave Community
- **Method:** `POST /communities/{community_id}/leave`
- **Rules:** Community `owner` cannot leave without first transferring ownership to another active member (`400 Bad Request`).

### 2.6 Change Member Role
- **Method:** `PUT /communities/{community_id}/members/{user_id}/role`
- **Permissions:** Community `owner` or `admin`.
- **Request Body:**
```json
{
  "role": "moderator"
}
```
- **Event Emitted:** `community.role_changed`

### 2.7 Transfer Ownership
- **Method:** `POST /communities/{community_id}/transfer-ownership`
- **Permissions:** Current community `owner` only.
- **Request Body:**
```json
{
  "new_owner_user_id": "new-owner-uuid"
}
```
- **Behavior:** Demotes current owner to `admin` and sets target member as `owner`.

### 2.8 Ban / Unban Member
- **Method:** `POST /communities/{community_id}/members/{user_id}/ban`
- **Method:** `POST /communities/{community_id}/members/{user_id}/unban`
- **Permissions:** Community `owner`, `admin`, or `moderator`. Cannot ban owner or higher roles.
- **Event Emitted:** `community.banned`

---

## 3. Community Feed (Canonical PostService Integration)

### 3.1 Fetch Community Feed
- **Method:** `GET /communities/{community_id}/feed`
- **Integration:** Delegates directly to `post_service.list_posts_by_source('community', community_id, cursor=cursor, viewer=current_user)`.
- **Visibility:** Evaluated via registered `SourceVisibilityResolver('community', ...)`:
  - If community is private, non-members receive `403 Forbidden`.
- **Response:** Standard cursor-paginated `PostResponse` list.

### 3.2 Create Post in Community
- **Method:** `POST /communities/{community_id}/posts`
- **Permissions:** Active members of the community only.
- **Integration:** Calls canonical `post_service.create_post(source_type='community', source_id=community_id, author=current_user, payload=...)`.

---

## 4. Moderation & Audit

### 4.1 Submit Community Report
- **Method:** `POST /communities/{community_id}/reports`
- **Permissions:** Active community members.
- **Request Body:**
```json
{
  "target_type": "post",
  "target_id": "post-uuid",
  "reason": "Harassment and rule violation",
  "details": "User repeatedly posting offensive comments contrary to community rule 1."
}
```

### 4.2 Review Moderation Queue
- **Method:** `GET /communities/{community_id}/moderation/queue`
- **Permissions:** Community `owner`, `admin`, or `moderator`.
- **Query Parameters:** `status` (`pending`, `reviewed`, `dismissed`, `action_taken`), `skip`, `limit`.

### 4.3 Remove Post from Community
- **Method:** `POST /communities/{community_id}/moderation/remove-post`
- **Permissions:** Community `owner`, `admin`, or `moderator`.
- **Request Body:**
```json
{
  "post_id": "post-uuid",
  "reason": "Violated Community Rule 2"
}
```
- **Behavior:**
  - Calls `post_service.delete_post(db, post_id, actor, is_moderator=True)`.
  - Records an entry in `community_moderation_logs`.
  - Emits `community.post_removed` domain event.

### 4.4 List Moderation Action Logs
- **Method:** `GET /communities/{community_id}/moderation/logs`
- **Permissions:** Community `owner`, `admin`, or `moderator`.
- **Response:** Audit history of moderator removals, bans, rule modifications, and status changes.

---

## 5. Domain Events Emitted

| Event Name | Trigger | Payload Keys |
|---|---|---|
| `community.created` | New community created | `community_id`, `name`, `creator_id` |
| `community.joined` | User joins public community | `community_id`, `user_id` |
| `community.join_requested` | User requests to join private/restricted community | `community_id`, `user_id` |
| `community.join_approved` | Moderator approves membership | `community_id`, `user_id`, `approved_by` |
| `community.role_changed` | Member role modified | `community_id`, `user_id`, `new_role`, `changed_by` |
| `community.banned` | Member banned from community | `community_id`, `user_id`, `reason`, `banned_by` |
| `community.post_removed` | Moderator removes post from community | `community_id`, `post_id`, `reason`, `removed_by` |

---

## 6. Error Codes

- `400 Bad Request`: Validation failure, slug conflict, or last-owner departure violation (`Owner cannot leave without transferring ownership`).
- `401 Unauthorized`: Missing or invalid Bearer JWT token.
- `403 Forbidden`: Insufficient role or permission for the target community action, or non-member accessing private community feed.
- `404 Not Found`: Community, membership, report, or post not found.
- `409 Conflict`: User already an active or pending member of the community.
