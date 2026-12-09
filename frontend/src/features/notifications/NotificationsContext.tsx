import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react';
import { NotificationsContext, type NotificationsContextValue } from './notifications-context';
import { notificationsMockAdapter } from './services/notificationsMockAdapter';
import type {
  NotificationFilter,
  NotificationItem,
  NotificationPreferences,
  NotificationsAdapter,
} from './types';

export interface NotificationsProviderProps {
  children: ReactNode;
  adapter?: NotificationsAdapter;
}

const DEFAULT_PREFERENCES: NotificationPreferences = {
  pinnedAnnouncements: true,
  repliesAndReactions: true,
  civicAndEventReminders: true,
};

export function NotificationsProvider({
  children,
  adapter = notificationsMockAdapter,
}: NotificationsProviderProps) {
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [preferences, setPreferences] = useState<NotificationPreferences>(DEFAULT_PREFERENCES);
  const [activeFilter, setActiveFilter] = useState<NotificationFilter>('all');
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const loadNotifications = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const payload = await adapter.fetchNotifications();
      setItems(payload.items);
      setPreferences(payload.preferences);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load notifications.');
    } finally {
      setIsLoading(false);
    }
  }, [adapter]);

  useEffect(() => {
    void loadNotifications();
  }, [loadNotifications]);

  const markAsRead = useCallback((notificationId: string) => {
    setItems((prev) =>
      prev.map((item) => (item.id === notificationId ? { ...item, isRead: true } : item)),
    );
  }, []);

  const markAllAsRead = useCallback(() => {
    setItems((prev) => prev.map((item) => ({ ...item, isRead: true })));
  }, []);

  const togglePreference = useCallback((key: keyof NotificationPreferences) => {
    setPreferences((prev) => ({
      ...prev,
      [key]: !prev[key],
    }));
  }, []);

  const unreadCount = useMemo(
    () => items.filter((item) => !item.isRead).length,
    [items],
  );

  const value = useMemo<NotificationsContextValue>(
    () => ({
      items,
      preferences,
      activeFilter,
      unreadCount,
      isLoading,
      error,
      setActiveFilter,
      reload: loadNotifications,
      markAsRead,
      markAllAsRead,
      togglePreference,
    }),
    [
      items,
      preferences,
      activeFilter,
      unreadCount,
      isLoading,
      error,
      loadNotifications,
      markAsRead,
      markAllAsRead,
      togglePreference,
    ],
  );

  return (
    <NotificationsContext.Provider value={value}>{children}</NotificationsContext.Provider>
  );
}
