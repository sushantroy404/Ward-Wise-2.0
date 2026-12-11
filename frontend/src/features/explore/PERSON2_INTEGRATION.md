# Person 2 Integration Guide — Communities & Explore (Phases 1–3)

## 1. Communities (`/communities` & `/communities/:slug`)
See also `frontend/src/features/communities/PERSON2_INTEGRATION.md`.
- **Exports (`@/features/communities`):** `CommunitiesPage`, `CommunityDetailPage`, `ConnectedCommunityDetailRightSidebar`, `CommunitiesProvider`, `useCommunities`.
- **Routes:** `ROUTES.communities` (`/communities`) and `ROUTES.communityDetail` (`/communities/:slug`).

## 2. Explore (`/explore`)
- **Exports (`@/features/explore`):**
  - `ExplorePage` (`{ currentUser?: UserSummary; adapter?: ExploreAdapter }`)
  - `ConnectedExploreRightSidebar` (reads active Explore state from `ExploreProvider`)
  - `ExploreProvider` (`{ children: ReactNode; adapter?: ExploreAdapter }`)
  - `useExplore`
  - `exploreMockAdapter` and Explore types (`ExploreCategory`, `ExplorePost`, `ExplorePerson`, `TrendingDiscussion`, `ExplorePayload`, `ExploreAdapter`).
- **Required Route:** `ROUTES.explore` (`/explore`) in `frontend/src/app/routes.ts`.
- **Integration in `frontend/src/app/App.tsx`:**
  1. Wrap `AppRoutes` inside `<ExploreProvider>`.
  2. Replace the `ROUTES.explore` `RoutePlaceholder` with `<ExplorePage currentUser={MOCK_CURRENT_USER} />`.
  3. When `location.pathname === ROUTES.explore`, pass `<ConnectedExploreRightSidebar />` to `AppLayout`'s `rightSidebar` prop.
- **Shared Dependencies:** `Card`, `Button`, `Input`, `IconButton`, `UserAvatar`, `PostCard` from `@/components/common`, `Community` and `communitiesMockAdapter` from `@/features/communities`.
