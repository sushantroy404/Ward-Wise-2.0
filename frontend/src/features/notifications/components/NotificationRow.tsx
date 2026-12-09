import { Link } from 'react-router-dom';
import { UserAvatar } from '@/components/common';
import { cn } from '@/lib/cn';
import type { NotificationCategory, NotificationItem } from '../types';

export interface NotificationRowProps {
  item: NotificationItem;
  onMarkRead: (notificationId: string) => void;
}

const BADGE_STYLE: Record<
  NotificationCategory,
  { icon: string; badgeClass: string; filled?: boolean }
> = {
  comment: {
    icon: 'chat_bubble',
    badgeClass: 'bg-light-primary text-light-on-primary dark:bg-dark-primary dark:text-dark-on-primary',
  },
  announcement: {
    icon: 'campaign',
    badgeClass: 'bg-amber text-on-amber',
  },
  reaction: {
    icon: 'favorite',
    badgeClass: 'bg-alert text-on-alert',
    filled: true,
  },
  follow: {
    icon: 'person_add',
    badgeClass: 'bg-light-primary text-light-on-primary dark:bg-dark-primary dark:text-dark-on-primary',
  },
  event: {
    icon: 'event',
    badgeClass:
      'bg-light-primary-container text-light-on-primary-container dark:bg-dark-primary-container dark:text-dark-on-primary-container',
  },
  grievance: {
    icon: 'account_balance',
    badgeClass:
      'bg-light-primary-container text-light-on-primary-container dark:bg-dark-primary-container dark:text-dark-on-primary-container',
  },
};

export function NotificationRow({ item, onMarkRead }: NotificationRowProps) {
  const badge = BADGE_STYLE[item.category];
  const isStandaloneIcon = !item.actorName;

  return (
    <li
      className={cn(
        'rounded transition-colors duration-state-change',
        !item.isRead
          ? 'bg-light-surface-hover dark:bg-dark-surface-hover'
          : 'hover:bg-light-surface-hover/70 dark:hover:bg-dark-surface-hover/70',
      )}
    >
      <div className="flex items-center justify-between gap-sm p-sm">
        <Link
          to={item.targetTo}
          onClick={() => onMarkRead(item.id)}
          className="flex items-center gap-md min-w-0 flex-1"
        >
          {isStandaloneIcon ? (
            <span
              className={cn(
                'w-11 h-11 rounded-full flex items-center justify-center shrink-0',
                badge.badgeClass,
              )}
            >
              <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                {badge.icon}
              </span>
            </span>
          ) : (
            <div className="relative shrink-0">
              <UserAvatar name={item.actorName!} src={item.actorAvatarUrl} size="lg" />
              <span
                className={cn(
                  'absolute -bottom-0.5 -right-0.5 w-5 h-5 rounded-full border-2 border-light-surface-container dark:border-dark-surface-container flex items-center justify-center',
                  badge.badgeClass,
                )}
              >
                <span
                  className={cn(
                    'material-symbols-outlined text-[11px]',
                    badge.filled && 'material-icon-filled',
                  )}
                  aria-hidden="true"
                >
                  {badge.icon}
                </span>
              </span>
            </div>
          )}

          <div className="min-w-0">
            <p className="font-body text-body-md text-light-on-surface dark:text-dark-on-surface">
              {item.messagePrefix}
              {item.actorLabel ? <strong>{item.actorLabel}</strong> : null}
              {item.messagePrefix && item.contextLabel ? <strong>{item.contextLabel}</strong> : null}
              {item.messageMiddle}
              {!item.messagePrefix && item.contextLabel ? <strong>{item.contextLabel}</strong> : null}
              {item.messageSuffix}
            </p>
            <span
              className={cn(
                'font-body text-body-sm',
                !item.isRead
                  ? 'text-light-primary dark:text-dark-primary font-semibold'
                  : 'text-light-on-surface-variant dark:text-dark-on-surface-variant',
              )}
            >
              {item.createdAtLabel}
            </span>
          </div>
        </Link>

        {!item.isRead ? (
          <div className="flex items-center gap-xs shrink-0">
            <button
              type="button"
              onClick={() => onMarkRead(item.id)}
              aria-label={`Mark notification from ${item.actorName ?? item.contextLabel ?? 'WardWise'} as read`}
              className="px-xs py-0.5 rounded font-label text-label-xs text-light-primary dark:text-dark-primary hover:bg-light-primary-container dark:hover:bg-dark-primary-container transition-colors duration-state-change"
            >
              Mark read
            </button>
            <span
              aria-label="Unread"
              className="w-2.5 h-2.5 rounded-full bg-light-primary dark:bg-dark-primary shrink-0"
            />
          </div>
        ) : null}
      </div>
    </li>
  );
}
