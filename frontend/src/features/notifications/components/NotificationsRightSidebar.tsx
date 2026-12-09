import { Card } from '@/components/common';
import type { NotificationItem, NotificationPreferences } from '../types';

export interface NotificationsRightSidebarProps {
  items: NotificationItem[];
  unreadCount: number;
  preferences: NotificationPreferences;
  onTogglePreference: (key: keyof NotificationPreferences) => void;
}

export function NotificationsRightSidebar({
  items,
  unreadCount,
  preferences,
  onTogglePreference,
}: NotificationsRightSidebarProps) {
  const announcementCount = items.filter((item) => item.category === 'announcement').length;
  const eventCivicCount = items.filter(
    (item) => item.category === 'event' || item.category === 'grievance',
  ).length;

  return (
    <>
      <Card as="section" aria-label="Activity Summary" padding="lg" className="flex flex-col gap-sm">
        <h2 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
          Activity Summary
        </h2>
        <div className="flex items-center justify-between py-xs border-b border-light-outline/60 dark:border-dark-outline">
          <span className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
            Unread updates
          </span>
          <span className="font-body text-body-md-strong text-light-primary dark:text-dark-primary tabular-nums">
            {unreadCount}
          </span>
        </div>
        <div className="flex items-center justify-between py-xs border-b border-light-outline/60 dark:border-dark-outline">
          <span className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
            Community announcements
          </span>
          <span className="font-body text-body-md-strong text-light-on-surface dark:text-dark-on-surface tabular-nums">
            {announcementCount}
          </span>
        </div>
        <div className="flex items-center justify-between py-xs">
          <span className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
            Upcoming event &amp; civic reminders
          </span>
          <span className="font-body text-body-md-strong text-light-on-surface dark:text-dark-on-surface tabular-nums">
            {eventCivicCount}
          </span>
        </div>
      </Card>

      <Card as="section" aria-label="Alert Preferences" padding="lg" className="flex flex-col gap-sm">
        <h2 className="font-label text-label-md text-light-on-surface-variant dark:text-dark-on-surface-variant uppercase tracking-wider">
          Alert Preferences
        </h2>
        <label className="flex items-center justify-between gap-sm cursor-pointer">
          <span className="font-body text-body-sm text-light-on-surface dark:text-dark-on-surface">
            Pinned announcements
          </span>
          <input
            type="checkbox"
            checked={preferences.pinnedAnnouncements}
            onChange={() => onTogglePreference('pinnedAnnouncements')}
            className="rounded border-light-outline dark:border-dark-outline text-light-primary dark:text-dark-primary focus:ring-light-primary dark:focus:ring-dark-primary"
          />
        </label>
        <label className="flex items-center justify-between gap-sm cursor-pointer">
          <span className="font-body text-body-sm text-light-on-surface dark:text-dark-on-surface">
            Replies &amp; reactions
          </span>
          <input
            type="checkbox"
            checked={preferences.repliesAndReactions}
            onChange={() => onTogglePreference('repliesAndReactions')}
            className="rounded border-light-outline dark:border-dark-outline text-light-primary dark:text-dark-primary focus:ring-light-primary dark:focus:ring-dark-primary"
          />
        </label>
        <label className="flex items-center justify-between gap-sm cursor-pointer">
          <span className="font-body text-body-sm text-light-on-surface dark:text-dark-on-surface">
            Civic &amp; event reminders
          </span>
          <input
            type="checkbox"
            checked={preferences.civicAndEventReminders}
            onChange={() => onTogglePreference('civicAndEventReminders')}
            className="rounded border-light-outline dark:border-dark-outline text-light-primary dark:text-dark-primary focus:ring-light-primary dark:focus:ring-dark-primary"
          />
        </label>
      </Card>
    </>
  );
}
