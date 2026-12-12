import { useMemo } from 'react';
import { BrowserRouter, Route, Routes, useLocation, useNavigate, useParams } from 'react-router-dom';
import { Card } from '@/components/common';
import { AppLayout } from '@/components/layout';
import {
  CommunitiesPage,
  CommunitiesProvider,
  CommunityDetailPage,
  ConnectedCommunityDetailRightSidebar,
} from '@/features/communities';
import {
  ConnectedEventsRightSidebar,
  EventsPage,
  EventsProvider,
} from '@/features/events';
import {
  ConnectedExploreRightSidebar,
  ExplorePage,
  ExploreProvider,
} from '@/features/explore';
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
import { GeminiInsightsPage } from '@/features/gemini-insights';
import { HelloSarkarPage } from '@/features/hello-sarkar';
import { GovernmentNoticesPage, NoticeDetailPage } from '@/features/government-notices';
import {
  AdminAuditActivityPage,
  AdminDashboardPage,
  AdminNoticeQueuePage,
  AdminNoticeReviewPage,
  AdminNoticeUploadPage,
  AdminPublicationHistoryPage,
} from '@/features/admin';
import { AuthProvider, LoginPage, ProtectedRoute } from '@/features/auth';
import { ADMIN_ROLES } from '@/types/auth';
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
  {
    id: 'dhulikhel',
    name: 'Dhulikhel Community',
    to: `${ROUTES.communities}/dhulikhel-community`,
  },
  {
    id: 'kathmandu',
    name: 'Kathmandu Valley Updates',
    to: `${ROUTES.communities}/kathmandu-valley-updates`,
  },
  {
    id: 'ku-students',
    name: 'KU Students Community',
    to: `${ROUTES.communities}/ku-students-community`,
  },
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

function ConnectedNoticeDetailPage() {
  const { id } = useParams<{ id?: string }>();
  const navigate = useNavigate();
  return (
    <NoticeDetailPage
      noticeId={id}
      onNavigateBack={() => navigate(-1)}
      onNavigateToNotice={(noticeId) => navigate(`${ROUTES.governmentNotices}/${noticeId}`)}
    />
  );
}

function ConnectedGeminiInsightsPage() {
  const { postId } = useParams<{ postId?: string }>();
  const navigate = useNavigate();
  return <GeminiInsightsPage postId={postId} onNavigateBack={() => navigate(-1)} />;
}

function ConnectedHelloSarkarPage() {
  const { postId } = useParams<{ postId?: string }>();
  const navigate = useNavigate();
  return <HelloSarkarPage postId={postId} onNavigateBack={() => navigate(-1)} />;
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
  const isExploreRoute = location.pathname === ROUTES.explore;
  const isCommunityDetailRoute = location.pathname.startsWith(`${ROUTES.communities}/`);
  const isEventsRoute = location.pathname === ROUTES.events;
  const isProfileRoute =
    location.pathname === ROUTES.profile || location.pathname.startsWith(`${ROUTES.profile}/`);
  const isSavedRoute = location.pathname === ROUTES.savedPosts;
  const isNotificationsRoute = location.pathname === ROUTES.notifications;
  const isPerson3FullWidthRoute =
    location.pathname.startsWith(ROUTES.geminiInsights) ||
    location.pathname.startsWith(ROUTES.helloSarkar) ||
    location.pathname.startsWith(ROUTES.governmentNotices);

  const activeRightSidebar = isFeedRoute ? (
    <ConnectedHomeFeedRightSidebar />
  ) : isExploreRoute ? (
    <ConnectedExploreRightSidebar />
  ) : isCommunityDetailRoute ? (
    <ConnectedCommunityDetailRightSidebar />
  ) : isEventsRoute ? (
    <ConnectedEventsRightSidebar />
  ) : isProfileRoute ? (
    <ConnectedProfileRightSidebar />
  ) : isSavedRoute ? (
    <ConnectedSavedPostsRightSidebar />
  ) : isNotificationsRoute ? (
    <ConnectedNotificationsRightSidebar />
  ) : isPerson3FullWidthRoute ? (
    undefined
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
          element={<ExplorePage currentUser={MOCK_CURRENT_USER} />}
        />
        <Route path={ROUTES.communities} element={<CommunitiesPage />} />
        <Route
          path={ROUTES.communityDetail}
          element={<CommunityDetailPage currentUser={MOCK_CURRENT_USER} />}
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
          element={<EventsPage currentUser={MOCK_CURRENT_USER} />}
        />
        <Route
          path={`${ROUTES.geminiInsights}/:postId?`}
          element={<ConnectedGeminiInsightsPage />}
        />
        <Route
          path={`${ROUTES.helloSarkar}/:postId?`}
          element={<ConnectedHelloSarkarPage />}
        />
        <Route
          path={ROUTES.governmentNotices}
          element={
            <GovernmentNoticesPage
              onSelectNotice={(id) => navigate(`${ROUTES.governmentNotices}/${id}`)}
              onNavigateBack={() => navigate(-1)}
            />
          }
        />
        <Route
          path={ROUTES.noticeDetail}
          element={<ConnectedNoticeDetailPage />}
        />
        <Route
          path={ROUTES.login}
          element={<LoginPage />}
        />
        <Route
          path={ROUTES.admin}
          element={
            <ProtectedRoute allowedRoles={ADMIN_ROLES}>
              <AdminDashboardPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/notices"
          element={
            <ProtectedRoute allowedRoles={ADMIN_ROLES}>
              <AdminNoticeQueuePage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/upload"
          element={
            <ProtectedRoute allowedRoles={ADMIN_ROLES}>
              <AdminNoticeUploadPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/notices/:draftId"
          element={
            <ProtectedRoute allowedRoles={ADMIN_ROLES}>
              <AdminNoticeReviewPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/history"
          element={
            <ProtectedRoute allowedRoles={ADMIN_ROLES}>
              <AdminPublicationHistoryPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/audit"
          element={
            <ProtectedRoute allowedRoles={ADMIN_ROLES}>
              <AdminAuditActivityPage />
            </ProtectedRoute>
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
      <AuthProvider>
        <BrowserRouter>
        <HomeFeedProvider>
          <CommunitiesProvider>
            <ExploreProvider>
              <EventsProvider>
                <ProfileProvider>
                  <SavedPostsProvider>
                    <NotificationsProvider>
                      <AppRoutes />
                    </NotificationsProvider>
                  </SavedPostsProvider>
                </ProfileProvider>
              </EventsProvider>
            </ExploreProvider>
          </CommunitiesProvider>
        </HomeFeedProvider>
      </BrowserRouter>
      </AuthProvider>
    </ThemeProvider>
  );
}

export default App;



