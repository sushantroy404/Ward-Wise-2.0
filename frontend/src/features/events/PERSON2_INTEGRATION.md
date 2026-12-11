# Person 2 Integration Guide — Events (Phase 4)

## 1. Exported Page, Right Sidebar & Provider

From `@/features/events` (`frontend/src/features/events/index.ts`):
- **Page Component:** `EventsPage` (`{ currentUser?: UserSummary; adapter?: EventsAdapter }`)
- **Right Sidebar Panel:** `ConnectedEventsRightSidebar` (shows *Your upcoming events* synced with `EventsProvider`) and `EventsRightSidebar`
- **Context Provider:** `EventsProvider` (`{ children: ReactNode; adapter?: EventsAdapter }`)
- **Hook:** `useEvents`
- **Adapter & Types:** `eventsMockAdapter`, `WardEvent`, `CreateEventInput`, `EventCategory`, `EventRsvpStatus`, `EventsAdapter`

## 2. Required Route

Canonical route constant in `frontend/src/app/routes.ts`:
- `ROUTES.events` (`/events`) -> `<EventsPage currentUser={MOCK_CURRENT_USER} />`

In `frontend/src/app/App.tsx`:
1. Wrap `AppRoutes` inside `<EventsProvider>`.
2. Replace the `ROUTES.events` `RoutePlaceholder` with `<EventsPage currentUser={MOCK_CURRENT_USER} />`.
3. When `location.pathname === ROUTES.events`, pass `<ConnectedEventsRightSidebar />` to `AppLayout`'s `rightSidebar` prop.

## 3. Shared Component Dependencies
- `@/components/common`: `Card`, `Button`, `Input`, `IconButton`
- `@/app/routes`: `ROUTES`
- `@/types/common`: `UserSummary`
- `@/lib/cn`: `cn`
