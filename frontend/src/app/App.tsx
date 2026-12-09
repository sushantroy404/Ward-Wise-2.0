import { useMemo } from 'react';
import { BrowserRouter, Route, Routes, useLocation, useNavigate } from 'react-router-dom';
import { Card } from '@/components/common';
import { AppLayout } from '@/components/layout';
import {
  ConnectedHomeFeedRightSidebar,
  HomeFeedPage,
  HomeFeedProvider,
  useHomeFeed,
} from '@/features/home-feed';
import {
  ConnectedNotificationsRightSidebar,
  NotificationsPage,
  NotificationsProvider,
  useNotifications,
} from '@/features/notifications';
import {
  ConnectedProfileRightSidebar,
  ProfilePage,
  ProfileProvider,
} from '@/features/profile';
import {
  ConnectedSavedPostsRightSidebar,
  SavedPostsPage,
  SavedPostsProvider,
} from '@/features/saved-posts';
import type { CommunityShortcut, LocalPulseItem, UserSummary } from '@/types/common';
import { SIDEBAR_NAV_ITEMS, TOP_NAV_ITEMS } from './navigation';
import { RoutePlaceholder } from './RoutePlaceholder';
import { ROUTES } from './routes';
import { ThemeProvider } from './ThemeProvider';

const MOCK_CURRENT_USER: UserSummary = {
  id: 'user-sita',
  name: 'Sita Gurung',
  subtitle: 'Nepal Community Member',
  isOnline: true,
};

const MOCK_COMMUNITIES: CommunityShortcut[] = [
  { id: 'dhulikhel', name: 'Dhulikhel Community', to: ROUTES.communities },
  { id: 'kathmandu', name: 'Kathmandu Valley Updates', to: ROUTES.communities },
  { id: 'ku-students', name: 'KU Students Community', to: ROUTES.communities },
];

const MOCK_LOCAL_PULSE: LocalPulseItem[] = [
  {
    id: 'pulse-1',
    icon: 'traffic',
    title: 'Araniko Hwy single-lane clearing by 4 PM',
    meta: 'Dhulikhel · 12m ago',
    to: ROUTES.explore,
  },
  {
    id: 'pulse-2',
    icon: 'water_drop',
    title: 'Ward 4 water supply scheduled 6–9 AM',
    meta: 'Kavre Ward 4 · 45m ago',
    to: ROUTES.explore,
  },
  {
    id: 'pulse-3',
    icon: 'forum',
    title: 'KU winter shuttle timetable poll open',
    meta: 'KU Students · 1h ago',
    to: ROUTES.communities,
  },
];

function PlaceholderRightSidebar() {
  return (
    <Card as="section" variant="default" padding="md" className="flex flex-col gap-xs">
      <h2 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
        Community Context
      </h2>
      <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
        Select Home to browse the national feed, composer, events, and suggested communities.
      </p>
    </Card>
  );
}

export function AppRoutes() {
  const location = useLocation();
  const navigate = useNavigate();
  const { searchQuery, setSearchQuery } = useHomeFeed();
  const { unreadCount } = useNotifications();

  const topNavItems = useMemo(
    () =>
      TOP_NAV_ITEMS.map((item) =>
        item.id === 'notifications' ? { ...item, badgeCount: unreadCount } : item,
      ),
    [unreadCount],
  );

  const sidebarNavItems = useMemo(
    () =>
      SIDEBAR_NAV_ITEMS.map((item) =>
        item.id === 'notifications' ? { ...item, badgeCount: unreadCount } : item,
      ),
    [unreadCount],
  );

  const isFeedRoute =
    location.pathname === ROUTES.home || location.pathname === ROUTES.following;
  const isProfileRoute =
    location.pathname === ROUTES.profile || location.pathname.startsWith(`${ROUTES.profile}/`);
  const isSavedRoute = location.pathname === ROUTES.savedPosts;
  const isNotificationsRoute = location.pathname === ROUTES.notifications;

  const activeRightSidebar = isFeedRoute ? (
    <ConnectedHomeFeedRightSidebar />
  ) : isProfileRoute ? (
    <ConnectedProfileRightSidebar />
  ) : isSavedRoute ? (
    <ConnectedSavedPostsRightSidebar />
  ) : isNotificationsRoute ? (
    <ConnectedNotificationsRightSidebar />
  ) : (
    <PlaceholderRightSidebar />
  );

  return (
    <AppLayout
      topNavItems={topNavItems}
      sidebarNavItems={sidebarNavItems}
      currentUser={MOCK_CURRENT_USER}
      communities={MOCK_COMMUNITIES}
      highlightLink={{
        label: 'Gemini Insights',
        to: ROUTES.geminiInsights,
        icon: (
          <svg className="w-3.5 h-3.5 fill-current" viewBox="0 0 24 24" aria-hidden="true">
            <path d="M12 2C12.4 7.3 16.7 11.6 22 12C16.7 12.4 12.4 16.7 12 22C11.6 16.7 7.3 12.4 2 12C7.3 11.6 11.6 7.3 12 2Z" />
          </svg>
        ),
      }}
      localPulse={MOCK_LOCAL_PULSE}
      searchValue={isFeedRoute ? searchQuery : undefined}
      onSearchChange={isFeedRoute ? setSearchQuery : undefined}
      onSearchSubmit={(value) => {
        setSearchQuery(value);
        if (!isFeedRoute) navigate(ROUTES.home);
      }}
      onCreateClick={() => {
        if (!isFeedRoute) navigate(ROUTES.home);
      }}
      rightSidebar={activeRightSidebar}
    >
      <Routes>
        <Route
          path={ROUTES.home}
          element={<HomeFeedPage currentUser={MOCK_CURRENT_USER} initialTab="for-you" />}
        />
        <Route
          path={ROUTES.following}
          element={<HomeFeedPage currentUser={MOCK_CURRENT_USER} initialTab="following" />}
        />
        <Route
          path={ROUTES.explore}
          element={
            <RoutePlaceholder
              title="Explore"
              ownerNote="Reserved route for Explore feature implementation."
            />
          }
        />
        <Route
          path={ROUTES.communities}
          element={
            <RoutePlaceholder
              title="Communities"
              ownerNote="Reserved route for Communities feature implementation."
            />
          }
        />
        <Route
          path={ROUTES.communityDetail}
          element={
            <RoutePlaceholder
              title="Community Detail"
              ownerNote="Reserved route for Community detail feature implementation."
            />
          }
        />
        <Route path={ROUTES.notifications} element={<NotificationsPage />} />
        <Route
          path={ROUTES.profile}
          element={<ProfilePage currentUser={MOCK_CURRENT_USER} />}
        />
        <Route
          path={ROUTES.userProfile}
          element={<ProfilePage currentUser={MOCK_CURRENT_USER} />}
        />
        <Route
          path={ROUTES.savedPosts}
          element={<SavedPostsPage currentUser={MOCK_CURRENT_USER} />}
        />
        <Route
          path={ROUTES.events}
          element={
            <RoutePlaceholder
              title="Events"
              ownerNote="Reserved route for Events feature implementation."
            />
          }
        />
        <Route
          path={ROUTES.geminiInsights}
          element={
            <RoutePlaceholder
              title="Gemini Insights"
              ownerNote="Reserved route for Gemini Insights feature implementation."
            />
          }
        />
        <Route
          path={ROUTES.helloSarkar}
          element={
            <RoutePlaceholder
              title="Hello Sarkar"
              ownerNote="Reserved route for Hello Sarkar feature implementation."
            />
          }
        />
        <Route
          path={ROUTES.admin}
          element={
            <RoutePlaceholder
              title="Admin"
              ownerNote="Reserved route for Admin feature implementation."
            />
          }
        />
        <Route
          path="*"
          element={
            <RoutePlaceholder
              title="Page Not Found"
              ownerNote="The requested route does not exist."
            />
          }
        />
      </Routes>
    </AppLayout>
  );
}

export function App() {
  return (
    <ThemeProvider>
      <BrowserRouter>
        <HomeFeedProvider>
          <ProfileProvider>
            <SavedPostsProvider>
              <NotificationsProvider>
                <AppRoutes />
              </NotificationsProvider>
            </SavedPostsProvider>
          </ProfileProvider>
        </HomeFeedProvider>
      </BrowserRouter>
    </ThemeProvider>
  );
}

export default App;
