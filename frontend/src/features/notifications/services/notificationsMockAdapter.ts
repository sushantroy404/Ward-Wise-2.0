import type { NotificationItem, NotificationsAdapter, NotificationsPayload } from '../types';

/**
 * Isolated mock adapter for Notifications until Person 4's backend API is connected.
 * Read/unread updates and alert preferences live in session state only and do not persist.
 */
const INITIAL_NOTIFICATIONS: NotificationItem[] = [
  {
    id: 'notif-1',
    group: 'new',
    category: 'comment',
    actorName: 'Ramesh Adhikari',
    actorLabel: 'Ramesh Adhikari',
    messageMiddle: ' replied to your comment in ',
    contextLabel: 'Dhulikhel Community',
    messageSuffix: '.',
    createdAtLabel: '14m ago',
    isRead: false,
    targetTo: '/',
  },
  {
    id: 'notif-2',
    group: 'new',
    category: 'announcement',
    actorName: 'Dhulikhel Community',
    messagePrefix: 'New pinned announcement in ',
    contextLabel: 'Dhulikhel Community',
    messageMiddle: ': Kavre Valley Drinking Water schedule.',
    createdAtLabel: '1h ago',
    isRead: false,
    targetTo: '/communities',
  },
  {
    id: 'notif-3',
    group: 'new',
    category: 'reaction',
    actorName: 'Anjali Tamang',
    actorLabel: 'Anjali Tamang',
    messageMiddle: ' and 18 others reacted to your post in ',
    contextLabel: 'Kathmandu Valley Updates',
    messageSuffix: '.',
    createdAtLabel: '2h ago',
    isRead: false,
    targetTo: '/',
  },
  {
    id: 'notif-4',
    group: 'new',
    category: 'follow',
    actorName: 'Bikash Shrestha',
    actorLabel: 'Bikash Shrestha',
    messageMiddle: ' started following your public posts.',
    createdAtLabel: '4h ago',
    isRead: false,
    targetTo: '/profile/user-ramesh',
  },
  {
    id: 'notif-5',
    group: 'new',
    category: 'comment',
    actorName: 'Nirmala Poudel',
    actorLabel: 'Nirmala Poudel',
    messageMiddle: ' mentioned you in ',
    contextLabel: 'Nepal Civic Forum',
    messageSuffix: '.',
    createdAtLabel: '5h ago',
    isRead: false,
    targetTo: '/',
  },
  {
    id: 'notif-6',
    group: 'earlier',
    category: 'event',
    messagePrefix: 'Reminder: ',
    contextLabel: 'Dhulikhel Heritage Walk',
    messageMiddle: ' starts tomorrow at 7:30 AM.',
    createdAtLabel: 'Yesterday',
    isRead: true,
    targetTo: '/events',
  },
  {
    id: 'notif-7',
    group: 'earlier',
    category: 'grievance',
    messagePrefix: 'Your ',
    contextLabel: 'Hello Sarkar',
    messageMiddle: ' grievance draft for Dhulikhel Ward 4 is saved and ready for review.',
    createdAtLabel: '2d ago',
    isRead: true,
    targetTo: '/hello-sarkar',
  },
];

export const notificationsMockAdapter: NotificationsAdapter = {
  isMock: true,

  async fetchNotifications(): Promise<NotificationsPayload> {
    return {
      items: INITIAL_NOTIFICATIONS.map((item) => ({ ...item })),
      preferences: {
        pinnedAnnouncements: true,
        repliesAndReactions: true,
        civicAndEventReminders: true,
      },
    };
  },
};
