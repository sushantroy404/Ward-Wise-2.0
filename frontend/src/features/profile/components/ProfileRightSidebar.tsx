import { Link } from 'react-router-dom';
import { Card, UserAvatar } from '@/components/common';
import type { UserProfile } from '../types';

export interface ProfileRightSidebarProps {
  profile: UserProfile | null;
}

export function ProfileRightSidebar({ profile }: ProfileRightSidebarProps) {
  if (!profile) {
    return (
      <Card as="section" padding="md" className="flex flex-col gap-xs">
        <div className="h-4 w-24 rounded bg-light-surface-hover dark:bg-dark-surface-hover animate-pulse" />
        <div className="h-12 w-full rounded bg-light-surface-hover dark:bg-dark-surface-hover animate-pulse" />
      </Card>
    );
  }

  const secondaryLine = [
    profile.publicLocation ? `Based in ${profile.publicLocation}` : null,
    profile.joinedLabel,
  ]
    .filter(Boolean)
    .join(' · ');

  return (
    <>
      <Card as="section" aria-label="About" padding="md" className="flex flex-col gap-xs">
        <h2 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
          About
        </h2>
        <p className="font-body text-body-sm text-light-on-surface dark:text-dark-on-surface text-pretty">
          {profile.bio}
        </p>
        <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
          {secondaryLine}
        </p>
      </Card>

      <Card as="section" aria-label="Communities" padding="md" className="flex flex-col gap-sm">
        <h2 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
          Communities
        </h2>
        {profile.communities.length > 0 ? (
          <ul className="flex flex-col gap-xs">
            {profile.communities.map((community) => (
              <li key={community.id}>
                <Link
                  to={community.to}
                  className="flex items-center gap-sm p-xs rounded hover:bg-light-surface-hover dark:hover:bg-dark-surface-hover transition-colors duration-state-change"
                >
                  <UserAvatar
                    name={community.name}
                    src={community.avatarUrl}
                    size="sm"
                    shape="rounded"
                  />
                  <span className="font-body text-body-md-strong text-light-on-surface dark:text-dark-on-surface truncate">
                    {community.name}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        ) : (
          <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
            No communities joined yet.
          </p>
        )}
      </Card>
    </>
  );
}
