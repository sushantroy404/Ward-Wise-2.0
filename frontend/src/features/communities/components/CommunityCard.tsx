import { Link } from 'react-router-dom';
import { ROUTES } from '@/app/routes';
import { Button, Card } from '@/components/common';
import { cn } from '@/lib/cn';
import {
  COMMUNITY_CATEGORY_LABELS,
  type Community,
  type CommunityAccessType,
} from '../types';

export interface CommunityCardProps {
  community: Community;
  isUpdating?: boolean;
  onToggleMembership: (community: Community) => void;
}

const ACCESS_LABEL: Record<CommunityAccessType, string> = {
  public: 'Public',
  private: 'Private',
  restricted: 'Restricted',
};

function formatMemberCount(count: number): string {
  if (count >= 1000) {
    return `${(count / 1000).toFixed(1).replace(/\.0$/, '')}k members`;
  }
  return `${count} ${count === 1 ? 'member' : 'members'}`;
}

export function CommunityCard({
  community,
  isUpdating = false,
  onToggleMembership,
}: CommunityCardProps) {
  const detailPath = `${ROUTES.communities}/${community.slug}`;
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

  return (
    <Card
      as="article"
      variant="elevated"
      padding="none"
      className="overflow-hidden flex flex-col justify-between"
    >
      <div>
        <Link to={detailPath} className="block group focus-visible:outline-none">
          <img
            src={community.coverImageUrl}
            alt={community.name}
            className="w-full h-36 object-cover border-b border-light-outline dark:border-dark-outline bg-light-surface-hover dark:bg-dark-surface-hover"
          />
        </Link>

        <div className="p-lg flex flex-col gap-sm">
          <div className="flex items-start justify-between gap-sm">
            <Link
              to={detailPath}
              className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface hover:text-light-primary dark:hover:text-dark-primary transition-colors duration-state-change leading-snug"
            >
              {community.name}
            </Link>

            <span
              className={cn(
                'shrink-0 px-sm py-0.5 rounded font-label text-label-xs uppercase tracking-wider',
                community.accessType === 'public'
                  ? 'bg-light-primary-container text-light-on-primary-container dark:bg-dark-primary-container dark:text-dark-on-primary-container'
                  : 'bg-light-surface-hover dark:bg-dark-surface-hover border border-light-outline dark:border-dark-outline text-light-on-surface-variant dark:text-dark-on-surface-variant',
              )}
            >
              {ACCESS_LABEL[community.accessType]}
            </span>
          </div>

          <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant line-clamp-2 leading-relaxed">
            {community.description}
          </p>

          <div className="flex flex-wrap items-center gap-xs text-light-on-surface-variant dark:text-dark-on-surface-variant font-body text-body-sm">
            <span className="px-sm py-0.5 rounded-full bg-light-surface-hover dark:bg-dark-surface-hover border border-light-outline dark:border-dark-outline font-label text-label-xs text-light-on-surface dark:text-dark-on-surface">
              {COMMUNITY_CATEGORY_LABELS[community.category]}
            </span>
            <span aria-hidden="true">·</span>
            <span className="truncate">{community.province}</span>
          </div>

          <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
            {community.locationLabel} · {formatMemberCount(community.memberCount)}
            {typeof community.postsPerDay === 'number' && community.postsPerDay > 0
              ? ` · ${community.postsPerDay} posts/day`
              : ''}
          </p>
        </div>
      </div>

      <div className="px-lg pb-lg pt-xs flex items-center gap-sm">
        <Button
          type="button"
          variant={actionVariant}
          size="md"
          fullWidth
          disabled={isUpdating}
          onClick={() => onToggleMembership(community)}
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
    </Card>
  );
}
