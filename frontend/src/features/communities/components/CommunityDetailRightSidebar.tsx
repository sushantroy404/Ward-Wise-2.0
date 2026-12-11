import { Link } from 'react-router-dom';
import { Card, UserAvatar } from '@/components/common';
import {
  COMMUNITY_CATEGORY_LABELS,
  type CommunityDetailPayload,
} from '../types';

export interface CommunityDetailRightSidebarProps {
  detail: CommunityDetailPayload | null;
}

export function CommunityDetailRightSidebar({
  detail,
}: CommunityDetailRightSidebarProps) {
  if (!detail) {
    return (
      <Card as="section" padding="md" className="flex flex-col gap-xs">
        <div className="h-4 w-32 rounded bg-light-surface-hover dark:bg-dark-surface-hover animate-pulse" />
        <div className="h-14 w-full rounded bg-light-surface-hover dark:bg-dark-surface-hover animate-pulse" />
      </Card>
    );
  }

  const { community, members, rules } = detail;
  const stewards = members.filter(
    (member) => member.role === 'admin' || member.role === 'moderator',
  );

  return (
    <>
      {/* About this community */}
      <Card
        as="section"
        aria-label="About this community"
        variant="elevated"
        padding="md"
        className="flex flex-col gap-sm"
      >
        <h2 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
          About this community
        </h2>
        <p className="font-body text-body-sm text-light-on-surface dark:text-dark-on-surface text-pretty">
          {community.description}
        </p>

        <dl className="flex flex-col gap-xs pt-xs border-t border-light-outline dark:border-dark-outline font-body text-body-sm">
          <div className="flex items-center gap-xs text-light-on-surface-variant dark:text-dark-on-surface-variant">
            <span className="material-symbols-outlined text-[16px]" aria-hidden="true">
              location_on
            </span>
            <span>
              {community.locationLabel} · {community.province}
            </span>
          </div>
          <div className="flex items-center gap-xs text-light-on-surface-variant dark:text-dark-on-surface-variant">
            <span className="material-symbols-outlined text-[16px]" aria-hidden="true">
              {community.accessType === 'public' ? 'public' : 'lock'}
            </span>
            <span>
              {community.accessType.charAt(0).toUpperCase() + community.accessType.slice(1)}{' '}
              · {COMMUNITY_CATEGORY_LABELS[community.category]}
            </span>
          </div>
          <div className="flex items-center gap-xs text-light-on-surface-variant dark:text-dark-on-surface-variant">
            <span className="material-symbols-outlined text-[16px]" aria-hidden="true">
              groups
            </span>
            <span>
              {community.memberCount.toLocaleString()} members
              {typeof community.postsPerDay === 'number' && community.postsPerDay > 0
                ? ` · ~${community.postsPerDay} posts/day`
                : ''}
            </span>
          </div>
        </dl>
      </Card>

      {/* Admins & Moderators */}
      <Card
        as="section"
        aria-label="Admins and moderators"
        variant="elevated"
        padding="md"
        className="flex flex-col gap-sm"
      >
        <h2 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
          Admins &amp; Moderators
        </h2>

        {stewards.length > 0 ? (
          <ul className="flex flex-col gap-sm">
            {stewards.map((steward) => (
              <li key={steward.id} className="flex items-center gap-sm min-w-0">
                <UserAvatar
                  name={steward.name}
                  src={steward.avatarUrl}
                  size="sm"
                  online={steward.isOnline}
                />
                <div className="min-w-0">
                  {steward.profileTo ? (
                    <Link
                      to={steward.profileTo}
                      className="font-body text-body-md-strong text-light-on-surface dark:text-dark-on-surface hover:underline truncate block"
                    >
                      {steward.name}
                    </Link>
                  ) : (
                    <p className="font-body text-body-md-strong text-light-on-surface dark:text-dark-on-surface truncate">
                      {steward.name}
                    </p>
                  )}
                  <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant truncate">
                    {steward.roleLabel ??
                      (steward.role === 'admin' ? 'Administrator' : 'Moderator')}
                  </p>
                </div>
              </li>
            ))}
          </ul>
        ) : (
          <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
            Community stewards are being assigned.
          </p>
        )}
      </Card>

      {/* Community Rules */}
      <Card
        as="section"
        aria-label="Community rules"
        variant="elevated"
        padding="md"
        className="flex flex-col gap-sm"
      >
        <h2 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
          Community rules
        </h2>
        {rules.length > 0 ? (
          <ol className="flex flex-col gap-xs list-decimal list-inside font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
            {rules.map((rule, index) => (
              <li key={index} className="leading-relaxed">
                {rule}
              </li>
            ))}
          </ol>
        ) : (
          <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
            Standard WardWise civic guidelines apply.
          </p>
        )}
      </Card>
    </>
  );
}
