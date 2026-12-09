import { createContext } from 'react';
import type {
  NotificationFilter,
  NotificationItem,
  NotificationPreferences,
} from './types';

export interface NotificationsContextValue {
  items: NotificationItem[];
  preferences: NotificationPreferences;
  activeFilter: NotificationFilter;
  unreadCount: number;
  isLoading: boolean;
  error: string | null;
  setActiveFilter: (filter: NotificationFilter) => void;
  reload: () => Promise<void>;
  markAsRead: (notificationId: string) => void;
  markAllAsRead: () => void;
  togglePreference: (key: keyof NotificationPreferences) => void;
}

export const NotificationsContext = createContext<NotificationsContextValue | undefined>(
  undefined,
);
