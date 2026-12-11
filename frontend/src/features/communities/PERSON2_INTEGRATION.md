# Person 2 Integration Guide — Communities (Phase 1 & Phase 2)

## 1. Exported Pages, Right Sidebar & Provider

From `@/features/communities` (`frontend/src/features/communities/index.ts`):

- **Discovery Page:** `CommunitiesPage` (`CommunitiesPageProps`: `{ adapter?: CommunitiesAdapter }`)
- **Generic Community Detail Page:** `CommunityDetailPage` (`CommunityDetailPageProps`: `{ currentUser?: UserSummary; slug?: string; adapter?: CommunitiesAdapter }`)
- **Right Sidebar Panel (for Detail Route):** `ConnectedCommunityDetailRightSidebar` (reads active detail state from `CommunitiesProvider`) and `CommunityDetailRightSidebar`
- **Context Provider:** `CommunitiesProvider` (`CommunitiesProviderProps`: `{ children: ReactNode; adapter?: CommunitiesAdapter }`)
  - Wrapping `AppRoutes` in `CommunitiesProvider` shares membership state across `CommunitiesPage`, `CommunityDetailPage`, and `ConnectedCommunityDetailRightSidebar`.
  - Both pages also self-wrap in `CommunitiesProvider` if rendered standalone in tests.
- **Hook:** `useCommunities`

## 2. Required Routes

Canonical route constants are already defined in `frontend/src/app/routes.ts`:

- **Discovery Route:** `ROUTES.communities` (`/communities`) -> `<CommunitiesPage />`
- **Dynamic Detail Route:** `ROUTES.communityDetail` (`/communities/:slug`) -> `<CommunityDetailPage currentUser={MOCK_CURRENT_USER} />`

In `frontend/src/app/App.tsx`:
1. Wrap `AppRoutes` inside `<CommunitiesProvider>` (similar to `HomeFeedProvider`, `ProfileProvider`, etc.).
2. Import `CommunitiesPage`, `CommunityDetailPage`, and `ConnectedCommunityDetailRightSidebar` from `@/features/communities`.
3. Replace the `ROUTES.communities` `RoutePlaceholder` with `<CommunitiesPage />`.
4. Replace the `ROUTES.communityDetail` `RoutePlaceholder` with `<CommunityDetailPage currentUser={MOCK_CURRENT_USER} />`.
5. When `location.pathname.startsWith(`${ROUTES.communities}/`)`, pass `<ConnectedCommunityDetailRightSidebar />` to `AppLayout`'s `rightSidebar` prop.
6. Update `MOCK_COMMUNITIES` shortcut links (e.g. `${ROUTES.communities}/dhulikhel-community`) to point directly to `/communities/:slug`.

## 3. Data Model (`frontend/src/features/communities/types.ts`)

- `Community`: `id`, `slug`, `name`, `description`, `category`, `coverImageUrl`, `locationLabel`, `province`, `memberCount`, `postsPerDay?`, `accessType` (`public | private | restricted`), `membershipStatus` (`not_joined | joined | request_pending`), `admins?`, `pinnedAnnouncement?`.
- `CommunityDetailPayload`: `community`, `posts` (`CommunityPost[]` extending `PostData`), `announcements` (`CommunityAnnouncement[]`), `members` (`CommunityMember[]`), `events` (`CommunityEvent[]`), `rules` (`string[]`).
- `CommunitiesAdapter`: `isMock`, `fetchCommunities()`, `fetchCommunityBySlug(slug)`, `fetchCommunityPosts(slug)`, `fetchCommunityAnnouncements(slug)`, `fetchCommunityMembers(slug)`, `fetchCommunityEvents(slug)`, `createCommunity(input)`, `updateMembership(communityId, nextStatus)`.

## 4. Shared Component Dependencies

Consumes only existing shared primitives and layout rules from `docs/team/CORE_FRONTEND_CONTRACT.md`:
- `@/components/common`: `Card`, `Button`, `Input`, `IconButton`, `UserAvatar`, `PostCard`
- `@/app/routes`: `ROUTES`
- `@/types/common`: `PostData`, `PostOverflowAction`, `UserSummary`
- `@/lib/cn`: `cn`
- Designed to render directly inside `AppLayout`'s `<main>` column (no duplicate `<main>` or navbar).

## 5. Backend Replacement Notes

Replace `communitiesMockAdapter` (`frontend/src/features/communities/services/communitiesMockAdapter.ts`) with a REST/API adapter implementing `CommunitiesAdapter` and pass it via `<CommunitiesProvider adapter={apiAdapter}>`.
