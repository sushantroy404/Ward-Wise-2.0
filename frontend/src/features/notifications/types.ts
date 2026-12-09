export type NotificationCategory =
  | 'comment'
  | 'announcement'
  | 'reaction'
  | 'follow'
  | 'event'
  | 'grievance';

export type NotificationFilter = 'all' | 'unread' | 'communities' | 'civic-events';

export type NotificationGroup = 'new' | 'earlier';

export interface NotificationItem {
  id: string;
  group: NotificationGroup;
  category: NotificationCategory;
  actorName?: string;
  actorAvatarUrl?: string;
  messagePrefix?: string;
  actorLabel?: string;
  messageMiddle: string;
  contextLabel?: string;
  messageSuffix?: string;
  createdAtLabel: string;
  isRead: boolean;
  targetTo: string;
}

export interface NotificationPreferences {
  pinnedAnnouncements: boolean;
  repliesAndReactions: boolean;
  civicAndEventReminders: boolean;
}

export interface NotificationsPayload {
  items: NotificationItem[];
  preferences: NotificationPreferences;
}

export interface NotificationsAdapter {
  readonly isMock: boolean;
  fetchNotifications: () => Promise<NotificationsPayload>;
}
