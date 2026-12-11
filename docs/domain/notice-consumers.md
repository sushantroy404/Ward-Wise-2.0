# Notice Consumers Architecture & Integration Contract

**Owner:** Person 2 (Communities & Engagement)  
**Co-Owners:** Person 1 (Core Backend / Posts Infrastructure), Person 3 (Civic Services & Notices)  
**Status:** Canonical Reference (Phases 7 & 8)

---

## 1. Context & Architectural Boundaries

In WardWise's 3-developer architecture:
- **Person 3** owns Government Notices, Municipality Services, and AI features.
- **Person 1** owns the canonical Post infrastructure (`PostService`), core User models, and central routing.
- **Person 2** owns Communities, Events, Explore, Unified Search, and Notifications.

To prevent duplicated schemas, redundant storage, or boundary leaks, **Person 2 never accesses internal notice tables or draft records directly**. All engagement features consume government notices through:
1. **Canonical Post Service (`PostService`)**: Notices are mirrored/source-tagged as posts with `source_type="government_notice"` and `category="government_notice"`.
2. **Read-Only Notice Read Service (`NoticeReadServiceProtocol`)**: Light contract interface providing metadata enrichment (`reference_number`, `priority`, `expiry_date`, `ward_number`, `department`, `status`).
3. **Domain Event Bus (`DomainEventBus`)**: Consuming notice lifecycle events (`notice.published`, `notice.deadline_approaching`).

```
              ┌──────────────────────────────────────┐
              │ Person 3: Civic Services & Notices   │
              └──────────────────┬───────────────────┘
                                 │ publishes
                                 ▼
                     ┌───────────────────────┐
                     │    DomainEventBus     │
                     └───────────┬───────────┘
                                 │
             ┌───────────────────┼───────────────────┐
             │ notice.published  │ notice.deadline   │
             ▼                   ▼                   ▼
┌─────────────────────────┐  ┌─────────────────────────┐
│ Person 2: Notifications │  │ Person 1: PostService   │
│ - Ward-targeted dispatch│  │ - Canonical Feed Mirror │
│ - Preference filtering  │  │ - Visibility: 'public'  │
│ - Deadline reminders    │  └───────────┬─────────────┘
└─────────────────────────┘              │
                                         ▼
                     ┌──────────────────────────────────────┐
                     │ Person 2: Explore & Unified Search   │
                     │ - list_posts_by_source('gov_notice') │
                     │ - search_posts(category='gov_notice')│
                     │ - NoticeReadService enrichment       │
                     │ - Zero Draft Leakage Enforcement     │
                     └──────────────────────────────────────┘
```

---

## 2. Notification Handlers & Background Jobs

### 2.1 `notice.published`
- **Trigger:** Emitted when a municipality official or ward admin publishes a civic notice.
- **Handler:** `on_notice_published` in `backend/app/modules/notifications/event_bus.py`.
- **Recipient Resolution:**
  - If specific `recipient_ids` are supplied, dispatches directly to them.
  - If omitted, resolves recipients dynamically via `UserLookupProtocol.list_users_by_ward(ward_number)` and `UserLookupProtocol.list_authority_followers(authority_id)`.
- **Draft Protection:**
  - If `is_published == False` or `status == "draft"`, event handling aborts immediately with zero notifications generated.
- **User Preferences:**
  - Evaluates `civic_and_event_reminders` preference; users who opted out are bypassed.

### 2.2 `notice.deadline_approaching`
- **Trigger:** Emitted by cron/scheduler or civic service when an application/hearing deadline is imminent (e.g. 7d, 3d, 1d).
- **Handler:** `on_notice_deadline_approaching` in `backend/app/modules/notifications/event_bus.py`.
- **Job Handler:** `handle_notice_deadline_reminder` (`engagement.notices.deadline_reminder`).
- **Idempotency:**
  - Generates notifications with deterministic target identifier: `target_id = f"deadline-{notice_id}-{days_remaining}d"`.
  - Re-running the job or receiving duplicate events produces zero duplicate notifications.
- **Draft Protection:**
  - Validates `status != "draft"` before dispatch.

### 2.3 `notice.withdrawn`
- **Trigger:** Emitted when a civic notice is retracted or cancelled by an authorized official.
- **Handler:** `on_notice_withdrawn` in `backend/app/modules/notifications/event_bus.py`.
- **Retraction Behavior:**
  - Removes all notifications matching `target_type="notice"` and `(target_id == notice_id or target_id.like(f"deadline-{notice_id}%"))` across all citizen inboxes.
  - Re-delivery safe: Multiple withdrawal events execute idempotently with zero errors.

---

## 3. Explore Government Notices Section & Ranking Formulation

- **Endpoint:** `GET /api/v1/explore`
- **Service Method:** `ExploreService.get_explore_feed(viewer, category, province, limit)`
- **Retrieval Pipeline:**
  1. Calls `PostService.list_posts_by_source(source_type="government_notice", source_id="government_notice", limit=limit, viewer=viewer)`.
  2. Queries `NoticeReadService.get_notice_metadata(notice_id)` to enrich items with reference numbers, official departments, and expiry dates.
  3. **Strict Draft & Withdrawal Guard:** Filters out any notice where `post.visibility in ("draft", "withdrawn")` or `metadata.status != "published"` or `metadata.is_withdrawn`.
  4. **Deterministic Ranking Formulation:** Notices are sorted by a composite score factoring:
     - **Recency:** 30-day linear decay ($100 - \text{days\_old} \times 3.33$).
     - **Deadline Proximity Boost:**
       - Imminent deadline (0–3 days): $+50.0 \dots +80.0$ points.
       - Approaching deadline (4–7 days): $+30.0 \dots +45.0$ points.
       - Far future deadline (8–14 days): $+10.0$ points.
       - Expired deadline ($\text{diff} < 0$): $-1000.0$ penalty (pushed to end or suppressed).
     - **Priority Weight:** `urgent`: $+30.0$, `important`: $+15.0$, `normal`: $+0.0$.
  5. Returns structured `GovernmentNoticeItem` cards in `ExploreFeedResponse.government_notices`.

---

## 4. Unified Search Integration

- **Endpoint:** `GET /api/v1/search?q={query}&type=notices`
- **Service Method:** `SearchService.search_notices(query, ward_number, limit, offset, viewer)`
- **Retrieval Rule:**
  - Queries `PostService.search_posts(query=query, category="government_notice", ward_number=ward_number, limit=limit, offset=offset, viewer=viewer)`.
  - Drafts are stripped by `PostService` and search post filters (`post.visibility != "draft"`).
  - Returns `SearchNoticeResult` with notice title, preview snippet, ward tag, and official timestamp.

---

## 5. Verification & Tests

The notice consumers integration is thoroughly verified in `backend/tests/test_phase7_notice_consumers.py`:
1. `test_notice_published_delivers_to_ward_residents_and_followers`: Ward residents and followers receive inbox notifications; opt-outs are respected.
2. `test_notice_published_never_triggers_for_draft_notices`: Draft notices produce zero inbox entries.
3. `test_notice_deadline_approaching_event_and_job_idempotency`: Deadline reminder job dispatches idempotently with deduplicated keys.
4. `test_notice_deadline_reminder_skips_unpublished_drafts`: Deadline reminder job skips draft notices.
5. `test_explore_section_government_notices_enrichment_and_draft_protection`: Explore feed contains enriched official notices and strictly zero draft posts.
6. `test_search_notices_via_post_service_hook_only`: Search returns published notices and excludes drafts without directly accessing internal notice tables.
