import type { NavItem } from '@/types/common';
import { ROUTES } from './routes';

export const TOP_NAV_ITEMS: NavItem[] = [
  { id: 'home', label: 'Home', to: ROUTES.home, icon: 'home', end: true },
  { id: 'explore', label: 'Explore', to: ROUTES.explore, icon: 'explore' },
  { id: 'communities', label: 'Communities', to: ROUTES.communities, icon: 'groups' },
  { id: 'notifications', label: 'Notifications', to: ROUTES.notifications, icon: 'notifications' },
  { id: 'profile', label: 'Profile', to: ROUTES.profile, icon: 'person' },
];

export const SIDEBAR_NAV_ITEMS: NavItem[] = [
  { id: 'home', label: 'Home', to: ROUTES.home, icon: 'home', end: true },
  { id: 'explore', label: 'Explore', to: ROUTES.explore, icon: 'explore' },
  { id: 'following', label: 'Following', to: ROUTES.following, icon: 'person_add_check' },
  { id: 'communities', label: 'Communities', to: ROUTES.communities, icon: 'groups' },
  { id: 'government-notices', label: 'Public Notices', to: ROUTES.governmentNotices, icon: 'campaign' },
  { id: 'notifications', label: 'Notifications', to: ROUTES.notifications, icon: 'notifications' },
  { id: 'saved', label: 'Saved Posts', to: ROUTES.savedPosts, icon: 'bookmark' },
  { id: 'events', label: 'Events', to: ROUTES.events, icon: 'event' },
];
