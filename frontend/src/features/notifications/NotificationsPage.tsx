import { useMemo } from 'react';
import { Card } from '@/components/common';
import { NotificationRow } from './components/NotificationRow';
import { NotificationsHeader } from './components/NotificationsHeader';
import { NotificationsRightSidebar } from './components/NotificationsRightSidebar';
import {
  NotificationsEmptyState,
  NotificationsErrorState,
  NotificationsLoadingSkeleton,
} from './components/NotificationsStates';
import { useNotifications } from './hooks/useNotifications';
import type { NotificationItem } from './types';

function matchesFilter(item: NotificationItem, filter: string): boolean {
  if (filter === 'unread') return !item.isRead;
  if (filter === 'communities') {
    return item.category === 'announcement' || item.category === 'comment' || item.category === 'reaction';
  }
  if (filter === 'civic-events') {
    return item.category === 'event' || item.category === 'grievance';
  }
  return true;
}

export function NotificationsPage() {
  const {
    items,
    activeFilter,
    unreadCount,
    isLoading,
    error,
    setActiveFilter,
    reload,
    markAsRead,
    markAllAsRead,
  } = useNotifications();

  const filteredItems = useMemo(
    () => items.filter((item) => matchesFilter(item, activeFilter)),
    [items, activeFilter],
  );

  const newItems = useMemo(
    () => filteredItems.filter((item) => item.group === 'new'),
    [filteredItems],
  );
  const earlierItems = useMemo(
    () => filteredItems.filter((item) => item.group === 'earlier'),
    [filteredItems],
  );

  return (
    <>
      <NotificationsHeader
        activeFilter={activeFilter}
        unreadCount={unreadCount}
        onFilterChange={setActiveFilter}
        onMarkAllRead={markAllAsRead}
      />

      {isLoading ? (
        <NotificationsLoadingSkeleton />
      ) : error ? (
        <NotificationsErrorState message={error} onRetry={() => void reload()} />
      ) : filteredItems.length === 0 ? (
        <NotificationsEmptyState
          hasFilter={activeFilter !== 'all'}
          onResetFilter={() => setActiveFilter('all')}
        />
      ) : (
        <>
          {newItems.length > 0 ? (
            <Card as="section" aria-label="New notifications" padding="lg" className="flex flex-col gap-sm">
              <h2 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
                New
              </h2>
              <ul className="flex flex-col gap-xs">
                {newItems.map((item) => (
                  <NotificationRow key={item.id} item={item} onMarkRead={markAsRead} />
                ))}
              </ul>
            </Card>
          ) : null}

          {earlierItems.length > 0 ? (
            <Card as="section" aria-label="Earlier notifications" padding="lg" className="flex flex-col gap-sm">
              <h2 className="font-title text-title-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
                Earlier
              </h2>
              <ul className="flex flex-col gap-xs">
                {earlierItems.map((item) => (
                  <NotificationRow key={item.id} item={item} onMarkRead={markAsRead} />
                ))}
              </ul>
            </Card>
          ) : null}
        </>
      )}
    </>
  );
}

export function ConnectedNotificationsRightSidebar() {
  const { items, unreadCount, preferences, togglePreference } = useNotifications();
  return (
    <NotificationsRightSidebar
      items={items}
      unreadCount={unreadCount}
      preferences={preferences}
      onTogglePreference={togglePreference}
    />
  );
}
