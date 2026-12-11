warning: in the working copy of 'frontend/src/app/App.tsx', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/src/features/government-notices/pages/GovernmentNoticesPage.tsx', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/src/features/government-notices/pages/NoticeDetailPage.tsx', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'frontend/src/test/appIntegration.test.tsx', LF will be replaced by CRLF the next time Git touches it
[1mdiff --git a/frontend/src/app/App.tsx b/frontend/src/app/App.tsx[m
[1mindex 36d97e2..bd32095 100644[m
[1m--- a/frontend/src/app/App.tsx[m
[1m+++ b/frontend/src/app/App.tsx[m
[36m@@ -1,5 +1,5 @@[m
 import { useMemo } from 'react';[m
[31m-import { BrowserRouter, Route, Routes, useLocation, useNavigate } from 'react-router-dom';[m
[32m+[m[32mimport { BrowserRouter, Route, Routes, useLocation, useNavigate, useParams } from 'react-router-dom';[m
 import { Card } from '@/components/common';[m
 import { AppLayout } from '@/components/layout';[m
 import {[m
[36m@@ -41,6 +41,9 @@[m [mimport {[m
   SavedPostsProvider,[m
 } from '@/features/saved-posts';[m
 import type { CommunityShortcut, LocalPulseItem, UserSummary } from '@/types/common';[m
[32m+[m[32mimport { GeminiInsightsPage } from '@/features/gemini-insights';[m
[32m+[m[32mimport { HelloSarkarPage } from '@/features/hello-sarkar';[m
[32m+[m[32mimport { GovernmentNoticesPage, NoticeDetailPage } from '@/features/government-notices';[m
 import { SIDEBAR_NAV_ITEMS, TOP_NAV_ITEMS } from './navigation';[m
 import { RoutePlaceholder } from './RoutePlaceholder';[m
 import { ROUTES } from './routes';[m
[36m@@ -108,6 +111,30 @@[m [mfunction PlaceholderRightSidebar() {[m
   );[m
 }[m
 [m
[32m+[m[32mfunction ConnectedNoticeDetailPage() {[m
[32m+[m[32m  const { id } = useParams<{ id?: string }>();[m
[32m+[m[32m  const navigate = useNavigate();[m
[32m+[m[32m  return ([m
[32m+[m[32m    <NoticeDetailPage[m
[32m+[m[32m      noticeId={id}[m
[32m+[m[32m      onNavigateBack={() => navigate(-1)}[m
[32m+[m[32m      onNavigateToNotice={(noticeId) => navigate(`${ROUTES.governmentNotices}/${noticeId}`)}[m
[32m+[m[32m    />[m
[32m+[m[32m  );[m
[32m+[m[32m}[m
[32m+[m
[32m+[m[32mfunction ConnectedGeminiInsightsPage() {[m
[32m+[m[32m  const { postId } = useParams<{ postId?: string }>();[m
[32m+[m[32m  const navigate = useNavigate();[m
[32m+[m[32m  return <GeminiInsightsPage postId={postId} onNavigateBack={() => navigate(-1)} />;[m
[32m+[m[32m}[m
[32m+[m
[32m+[m[32mfunction ConnectedHelloSarkarPage() {[m
[32m+[m[32m  const { postId } = useParams<{ postId?: string }>();[m
[32m+[m[32m  const navigate = useNavigate();[m
[32m+[m[32m  return <HelloSarkarPage postId={postId} onNavigateBack={() => navigate(-1)} />;[m
[32m+[m[32m}[m
[32m+[m
 export function AppRoutes() {[m
   const location = useLocation();[m
   const navigate = useNavigate();[m
[36m@@ -139,6 +166,10 @@[m [mexport function AppRoutes() {[m
     location.pathname === ROUTES.profile || location.pathname.startsWith(`${ROUTES.profile}/`);[m
   const isSavedRoute = location.pathname === ROUTES.savedPosts;[m
   const isNotificationsRoute = location.pathname === ROUTES.notifications;[m
[32m+[m[32m  const isPerson3FullWidthRoute =[m
[32m+[m[32m    location.pathname.startsWith(ROUTES.geminiInsights) ||[m
[32m+[m[32m    location.pathname.startsWith(ROUTES.helloSarkar) ||[m
[32m+[m[32m    location.pathname.startsWith(ROUTES.governmentNotices);[m
 [m
   const activeRightSidebar = isFeedRoute ? ([m
     <ConnectedHomeFeedRightSidebar />[m
[36m@@ -154,6 +185,8 @@[m [mexport function AppRoutes() {[m
     <ConnectedSavedPostsRightSidebar />[m
   ) : isNotificationsRoute ? ([m
     <ConnectedNotificationsRightSidebar />[m
[32m+[m[32m  ) : isPerson3FullWidthRoute ? ([m
[32m+[m[32m    undefined[m
   ) : ([m
     <PlaceholderRightSidebar />[m
   );[m
[36m@@ -221,23 +254,26 @@[m [mexport function AppRoutes() {[m
           element={<EventsPage currentUser={MOCK_CURRENT_USER} />}[m
         />[m
         <Route[m
[31m-          path={ROUTES.geminiInsights}[m
[31m-          element={[m
[31m-            <RoutePlaceholder[m
[31m-              title="Gemini Insights"[m
[31m-              ownerNote="Reserved route for Gemini Insights feature implementation."[m
[31m-            />[m
[31m-          }[m
[32m+[m[32m          path={`${ROUTES.geminiInsights}/:postId?`}[m
[32m+[m[32m          element={<ConnectedGeminiInsightsPage />}[m
         />[m
         <Route[m
[31m-          path={ROUTES.helloSarkar}[m
[32m+[m[32m          path={`${ROUTES.helloSarkar}/:postId?`}[m
[32m+[m[32m          element={<ConnectedHelloSarkarPage />}[m
[32m+[m[32m        />[m
[32m+[m[32m        <Route[m
[32m+[m[32m          path={ROUTES.governmentNotices}[m
           element={[m
[31m-            <RoutePlaceholder[m
[31m-              title="Hello Sarkar"[m
[31m-              ownerNote="Reserved route for Hello Sarkar feature implementation."[m
[32m+[m[32m            <GovernmentNoticesPage[m
[32m+[m[32m              onSelectNotice={(id) => navigate(`${ROUTES.governmentNotices}/${id}`)}[m
[32m+[m[32m              onNavigateBack={() => navigate(-1)}[m
             />[m
           }[m
         />[m
[32m+[m[32m        <Route[m
[32m+[m[32m          path={ROUTES.noticeDetail}[m
[32m+[m[32m          element={<ConnectedNoticeDetailPage />}[m
[32m+[m[32m        />[m
         <Route[m
           path={ROUTES.admin}[m
           element={[m
[36m@@ -286,3 +322,6 @@[m [mexport function App() {[m
 }[m
 [m
 export default App;[m
[41m+[m
[41m+[m
[41m+[m
[1mdiff --git a/frontend/src/app/navigation.ts b/frontend/src/app/navigation.ts[m
[1mindex 891887c..cafab90 100644[m
[1m--- a/frontend/src/app/navigation.ts[m
[1m+++ b/frontend/src/app/navigation.ts[m
[36m@@ -14,6 +14,7 @@[m [mexport const SIDEBAR_NAV_ITEMS: NavItem[] = [[m
   { id: 'explore', label: 'Explore', to: ROUTES.explore, icon: 'explore' },[m
   { id: 'following', label: 'Following', to: ROUTES.following, icon: 'person_add_check' },[m
   { id: 'communities', label: 'Communities', to: ROUTES.communities, icon: 'groups' },[m
[32m+[m[32m  { id: 'government-notices', label: 'Public Notices', to: ROUTES.governmentNotices, icon: 'campaign' },[m
   { id: 'notifications', label: 'Notifications', to: ROUTES.notifications, icon: 'notifications' },[m
   { id: 'saved', label: 'Saved Posts', to: ROUTES.savedPosts, icon: 'bookmark' },[m
   { id: 'events', label: 'Events', to: ROUTES.events, icon: 'event' },[m
[1mdiff --git a/frontend/src/app/routes.ts b/frontend/src/app/routes.ts[m
[1mindex 464ad1a..d2b9933 100644[m
[1m--- a/frontend/src/app/routes.ts[m
[1m+++ b/frontend/src/app/routes.ts[m
[36m@@ -11,5 +11,7 @@[m [mexport const ROUTES = {[m
   events: '/events',[m
   geminiInsights: '/gemini-insights',[m
   helloSarkar: '/hello-sarkar',[m
[32m+[m[32m  governmentNotices: '/notices',[m
[32m+[m[32m  noticeDetail: '/notices/:id',[m
   admin: '/admin',[m
 } as const;[m
[1mdiff --git a/frontend/src/features/government-notices/components/NoticeAttachmentList.tsx b/frontend/src/features/government-notices/components/NoticeAttachmentList.tsx[m
[1mindex 158d042..3600537 100644[m
[1m--- a/frontend/src/features/government-notices/components/NoticeAttachmentList.tsx[m
[1m+++ b/frontend/src/features/government-notices/components/NoticeAttachmentList.tsx[m
[36m@@ -28,7 +28,7 @@[m [mexport const NoticeAttachmentList: React.FC<NoticeAttachmentListProps> = ({[m
     return {[m
       id: `att-${index + 1}`,[m
       name: isGazette[m
[31m-        ? `Official_Gazette_Executive_Order_${referenceNumber.replace(/[\/\s]/g, '_')}.pdf`[m
[32m+[m[32m        ? `Official_Gazette_Executive_Order_${referenceNumber.replace(/[/\s]/g, '_')}.pdf`[m
         : `Technical_Annexure_Schedule_${index + 1}.pdf`,[m
       size: `${(1.2 + index * 0.7).toFixed(1)} MB`,[m
       fileType: 'PDF Document',[m
[1mdiff --git a/frontend/src/features/government-notices/pages/GovernmentNoticesPage.tsx b/frontend/src/features/government-notices/pages/GovernmentNoticesPage.tsx[m
[1mindex e95db10..6872d55 100644[m
[1m--- a/frontend/src/features/government-notices/pages/GovernmentNoticesPage.tsx[m
[1m+++ b/frontend/src/features/government-notices/pages/GovernmentNoticesPage.tsx[m
[36m@@ -136,7 +136,7 @@[m [mexport const GovernmentNoticesPage: React.FC<GovernmentNoticesPageProps> = ({[m
   };[m
 [m
   return ([m
[31m-    <main className="min-h-screen bg-light-surface text-light-on-surface py-6 px-4 sm:px-6 lg:px-8">[m
[32m+[m[32m    <div className="min-h-screen bg-light-surface text-light-on-surface py-6 px-4 sm:px-6 lg:px-8">[m
       <div className="max-w-5xl mx-auto space-y-6">[m
         {/* Navigation & Header */}[m
         <header className="space-y-4">[m
[36m@@ -291,6 +291,6 @@[m [mexport const GovernmentNoticesPage: React.FC<GovernmentNoticesPageProps> = ({[m
           </p>[m
         </footer>[m
       </div>[m
[31m-    </main>[m
[32m+[m[32m    </div>[m
   );[m
 };[m
[1mdiff --git a/frontend/src/features/government-notices/pages/NoticeDetailPage.tsx b/frontend/src/features/government-notices/pages/NoticeDetailPage.tsx[m
[1mindex 2ddba9d..4454f39 100644[m
[1m--- a/frontend/src/features/government-notices/pages/NoticeDetailPage.tsx[m
[1m+++ b/frontend/src/features/government-notices/pages/NoticeDetailPage.tsx[m
[36m@@ -32,16 +32,16 @@[m [mexport const NoticeDetailPage: React.FC<NoticeDetailPageProps> = ({[m
 [m
   if (!currentNotice) {[m
     return ([m
[31m-      <main className="min-h-screen bg-light-surface text-light-on-surface py-10 px-4 sm:px-6 lg:px-8">[m
[32m+[m[32m      <div className="min-h-screen bg-light-surface text-light-on-surface py-10 px-4 sm:px-6 lg:px-8">[m
         <div className="max-w-3xl mx-auto">[m
           <NoticeNotFound noticeId={noticeId} onNavigateBack={onNavigateBack} />[m
         </div>[m
[31m-      </main>[m
[32m+[m[32m      </div>[m
     );[m
   }[m
 [m
   return ([m
[31m-    <main className="min-h-screen bg-light-surface text-light-on-surface py-6 px-4 sm:px-6 lg:px-8">[m
[32m+[m[32m    <div className="min-h-screen bg-light-surface text-light-on-surface py-6 px-4 sm:px-6 lg:px-8">[m
       <div className="max-w-5xl mx-auto space-y-6">[m
         {/* Navigation & Header */}[m
         <NoticeDetailHeader[m
[36m@@ -88,6 +88,6 @@[m [mexport const NoticeDetailPage: React.FC<NoticeDetailPageProps> = ({[m
           </p>[m
         </footer>[m
       </div>[m
[31m-    </main>[m
[32m+[m[32m    </div>[m
   );[m
 };[m
[1mdiff --git a/frontend/src/test/appIntegration.test.tsx b/frontend/src/test/appIntegration.test.tsx[m
[1mindex a4971a8..484f657 100644[m
[1m--- a/frontend/src/test/appIntegration.test.tsx[m
[1m+++ b/frontend/src/test/appIntegration.test.tsx[m
[36m@@ -1,4 +1,4 @@[m
[31m-import { fireEvent, render, screen } from '@testing-library/react';[m
[32m+[m[32mimport { fireEvent, render, screen, within } from '@testing-library/react';[m
 import { MemoryRouter } from 'react-router-dom';[m
 import { describe, expect, it } from 'vitest';[m
 import { AppRoutes } from '@/app/App';[m
[36m@@ -49,7 +49,8 @@[m [mdescribe('WardWise Frontend Integration', () => {[m
     expect(await screen.findByRole('heading', { name: 'Discover Communities' })).toBeInTheDocument();[m
 [m
     // Navigate to Community Detail via card link[m
[31m-    const detailLink = await screen.findByRole('link', { name: 'Pokhara & Phewa Conservation' });[m
[32m+[m[32m    const communityCard = (await screen.findByText('Pokhara & Phewa Conservation')).closest('article')!;[m
[32m+[m[32m    const detailLink = within(communityCard).getByText('Pokhara & Phewa Conservation');[m
     fireEvent.click(detailLink);[m
     expect([m
       await screen.findByRole('heading', { name: 'Pokhara & Phewa Conservation' }),[m
[36m@@ -92,4 +93,24 @@[m [mdescribe('WardWise Frontend Integration', () => {[m
     renderIntegratedApp('/communities/dhulikhel');[m
     expect(await screen.findByRole('heading', { name: 'Dhulikhel Community' })).toBeInTheDocument();[m
   });[m
[32m+[m
[32m+[m[32m  it('renders Person 3 integrated routes: Public Notices, Notice Detail, Gemini Insights, and Hello Sarkar', async () => {[m
[32m+[m[32m    const noticesRender = renderIntegratedApp('/notices');[m
[32m+[m[32m    expect(await screen.findByText('Public Government Notices')).toBeInTheDocument();[m
[32m+[m[32m    // Navigate to notice detail by clicking on a notice title[m
[32m+[m[32m    const noticeHeading = await screen.findByText(/Urgent Pipeline Replacement/);[m
[32m+[m[32m    fireEvent.click(noticeHeading);[m
[32m+[m[32m    expect((await screen.findAllByText(/KMC-W4-2083\/09-012/))[0]).toBeInTheDocument();[m
[32m+[m[32m    noticesRender.unmount();[m
[32m+[m
[32m+[m[32m    const geminiRender = renderIntegratedApp('/gemini-insights/post-test-101');[m
[32m+[m[32m    expect(await screen.findByText(/post #post-test-101/)).toBeInTheDocument();[m
[32m+[m[32m    expect(screen.getByRole('heading', { name: 'Gemini Insights' })).toBeInTheDocument();[m
[32m+[m[32m    geminiRender.unmount();[m
[32m+[m
[32m+[m[32m    const helloSarkarRender = renderIntegratedApp('/hello-sarkar/post-test-101');[m
[32m+[m[32m    expect(await screen.findByText(/community post #post-test-101/)).toBeInTheDocument();[m
[32m+[m[32m    expect(screen.getByText('Prepare Grievance for Hello Sarkar')).toBeInTheDocument();[m
[32m+[m[32m    helloSarkarRender.unmount();[m
[32m+[m[32m  });[m
 });[m
