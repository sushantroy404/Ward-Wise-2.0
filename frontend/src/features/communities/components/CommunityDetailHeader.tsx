import { Link } from 'react-router-dom';
import { ROUTES } from '@/app/routes';
import { Button, Card } from '@/components/common';
import { cn } from '@/lib/cn';
import {
  COMMUNITY_CATEGORY_LABELS,
  type Community,
  type CommunityAccessType,
  type CommunityDetailTab,
} from '../types';

export interface CommunityDetailHeaderProps {
  community: Community;
  activeTab: CommunityDetailTab;
  announcementsCount: number;
  membersCount: number;
  eventsCount: number;
  isUpdatingMembership?: boolean;
  onTabChange: (tab: CommunityDetailTab) => void;
  onToggleMembership: () => void;
}

const ACCESS_LABEL: Record<CommunityAccessType, string> = {
  public: 'Public',
  private: 'Private',
  restricted: 'Restricted',
};

function formatExactMemberCount(count: number): string {
  return `${count.toLocaleString()} ${count === 1 ? 'member' : 'members'}`;
}

export function CommunityDetailHeader({
  community,
  activeTab,
  announcementsCount,
  membersCount,
  eventsCount,
  isUpdatingMembership = false,
  onTabChange,
  onToggleMembership,
}: CommunityDetailHeaderProps) {
  const isJoined = community.membershipStatus === 'joined';
  const isPending = community.membershipStatus === 'request_pending';

  const actionLabel = isJoined
    ? 'Joined'
    : isPending
      ? 'Request Pending'
      : community.accessType === 'public'
        ? 'Join Community'
        : 'Request to Join';

  const actionVariant = isJoined
    ? 'secondary'
    : isPending || community.accessType !== 'public'
      ? 'subtle'
      : 'primary';

  const tabs: Array<{ id: CommunityDetailTab; label: string }> = [
    { id: 'feed', label: 'Feed' },
    {
      id: 'announcements',
      label: announcementsCount > 0 ? `Announcements (${announcementsCount})` : 'Announcements',
    },
    { id: 'members', label: `Members (${membersCount})` },
    { id: 'events', label: eventsCount > 0 ? `Events (${eventsCount})` : 'Events' },
  ];

  return (
    <Card as="section" variant="default" padding="none" className="overflow-hidden">
      <div className="px-lg py-sm border-b border-light-outline dark:border-dark-outline flex items-center justify-between gap-sm bg-light-surface-container dark:bg-dark-surface-container">
        <Link
          to={ROUTES.communities}
          className="inline-flex items-center gap-xs font-label text-label-md text-light-primary dark:text-dark-primary hover:underline"
        >
          <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
            arrow_back
          </span>
          <span>Back to Communities</span>
        </Link>

        <span className="font-label text-label-xs text-light-on-surface-variant dark:text-dark-on-surface-variant">
          {COMMUNITY_CATEGORY_LABELS[community.category]}
        </span>
      </div>

      <img
        src={community.coverImageUrl}
        alt={community.name}
        className="w-full h-40 sm:h-48 object-cover border-b border-light-outline dark:border-dark-outline bg-light-surface-hover dark:bg-dark-surface-hover"
      />

      <div className="p-lg flex flex-col gap-md">
        <div className="flex flex-wrap items-start justify-between gap-md">
          <div className="min-w-0 flex-1 flex flex-col gap-xs">
            <div className="flex flex-wrap items-center gap-sm">
              <h1 className="font-title text-title-lg text-light-on-surface dark:text-dark-on-surface">
                {community.name}
              </h1>
              <span
                className={cn(
                  'px-sm py-0.5 rounded font-label text-label-xs uppercase tracking-wider',
                  community.accessType === 'public'
                    ? 'bg-light-primary-container text-light-on-primary-container dark:bg-dark-primary-container dark:text-dark-on-primary-container'
                    : 'bg-light-surface-hover dark:bg-dark-surface-hover border border-light-outline dark:border-dark-outline text-light-on-surface-variant dark:text-dark-on-surface-variant',
                )}
              >
                {ACCESS_LABEL[community.accessType]}
              </span>
            </div>

            <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
              {community.province} · {community.locationLabel} ·{' '}
              {formatExactMemberCount(community.memberCount)}
            </p>

            <p className="font-body text-body-md text-light-on-surface dark:text-dark-on-surface text-pretty">
              {community.description}
            </p>
          </div>

          <div className="flex items-center gap-sm shrink-0">
            <Button
              type="button"
              variant={actionVariant}
              size="md"
              disabled={isUpdatingMembership}
              onClick={onToggleMembership}
              leftIcon={
                <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
                  {isJoined ? 'check' : isPending ? 'schedule' : 'group_add'}
                </span>
              }
              aria-label={
                isJoined
                  ? `Leave ${community.name}`
                  : isPending
                    ? `Cancel join request for ${community.name}`
                    : `${actionLabel} ${community.name}`
              }
            >
              {actionLabel}
            </Button>
          </div>
        </div>
      </div>

      <div
        role="tablist"
        aria-label="Community sections"
        className="px-lg py-sm border-t border-light-outline dark:border-dark-outline flex flex-wrap gap-xs"
      >
        {tabs.map((tab) => {
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              role="tab"
              aria-selected={isActive}
              onClick={() => onTabChange(tab.id)}
              className={cn(
                'px-md py-xs rounded font-label text-label-md transition-colors duration-state-change focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-primary dark:focus-visible:ring-dark-primary',
                isActive
                  ? 'bg-light-primary-container text-light-on-primary-container dark:bg-dark-primary-container dark:text-dark-on-primary-container'
                  : 'text-light-on-surface-variant dark:text-dark-on-surface-variant hover:bg-light-surface-hover dark:hover:bg-dark-surface-hover',
              )}
            >
              {tab.label}
            </button>
          );
        })}
      </div>
    </Card>
  );
}
