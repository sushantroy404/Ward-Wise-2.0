import { Link } from 'react-router-dom';
import { ROUTES } from '@/app/routes';
import { Button, Card, UserAvatar } from '@/components/common';
import type { Community } from '@/features/communities';
import type { ExplorePerson } from '../types';

export interface DiscoverCommunitiesSectionProps {
  communities: Community[];
  onToggleJoin: (community: Community) => void;
}

export function DiscoverCommunitiesSection({
  communities,
  onToggleJoin,
}: DiscoverCommunitiesSectionProps) {
  if (communities.length === 0) return null;

  return (
    <Card
      as="section"
      aria-label="Discover communities"
      variant="elevated"
      padding="lg"
      className="flex flex-col gap-sm"
    >
      <div className="flex items-center justify-between gap-sm">
        <h2 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
          Discover communities
        </h2>
        <Link
          to={ROUTES.communities}
          className="font-label text-label-md text-light-primary dark:text-dark-primary hover:underline"
        >
          See all communities &gt;
        </Link>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-sm">
        {communities.slice(0, 4).map((community) => {
          const isJoined = community.membershipStatus === 'joined';
          const isPending = community.membershipStatus === 'request_pending';
          const actionLabel = isJoined
            ? 'Joined'
            : isPending
              ? 'Pending'
              : community.accessType === 'public'
                ? 'Join'
                : 'Request';

          return (
            <div
              key={community.id}
              className="flex items-center justify-between gap-sm p-sm rounded bg-light-surface-hover/60 dark:bg-dark-surface-hover border border-light-outline dark:border-dark-outline"
            >
              <Link
                to={`${ROUTES.communities}/${community.slug}`}
                className="flex items-center gap-sm min-w-0"
              >
                <UserAvatar
                  name={community.name}
                  src={community.coverImageUrl}
                  size="md"
                  shape="rounded"
                />
                <div className="min-w-0">
                  <p className="font-body text-body-md-strong text-light-on-surface dark:text-dark-on-surface truncate hover:underline">
                    {community.name}
                  </p>
                  <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant truncate">
                    {community.locationLabel} · {community.province.replace(' Province', '')}
                  </p>
                </div>
              </Link>

              <Button
                type="button"
                variant={isJoined ? 'secondary' : 'subtle'}
                size="sm"
                onClick={() => onToggleJoin(community)}
                className="shrink-0"
              >
                {actionLabel}
              </Button>
            </div>
          );
        })}
      </div>
    </Card>
  );
}

export interface DiscoverPeopleSectionProps {
  people: ExplorePerson[];
  onToggleFollow: (personId: string) => void;
}

export function DiscoverPeopleSection({
  people,
  onToggleFollow,
}: DiscoverPeopleSectionProps) {
  if (people.length === 0) return null;

  return (
    <Card
      as="section"
      aria-label="Discover people"
      variant="elevated"
      padding="lg"
      className="flex flex-col gap-sm"
    >
      <h2 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
        People across Nepal
      </h2>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-sm">
        {people.slice(0, 4).map((person) => (
          <div
            key={person.id}
            className="flex items-center justify-between gap-sm p-sm rounded bg-light-surface-hover/60 dark:bg-dark-surface-hover border border-light-outline dark:border-dark-outline"
          >
            <Link to={person.profileTo} className="flex items-center gap-sm min-w-0">
              <UserAvatar
                name={person.name}
                src={person.avatarUrl}
                size="md"
                online={person.isOnline}
              />
              <div className="min-w-0">
                <p className="font-body text-body-md-strong text-light-on-surface dark:text-dark-on-surface truncate hover:underline">
                  {person.name}
                </p>
                <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant truncate">
                  {person.roleLabel} · {person.locationLabel}
                </p>
              </div>
            </Link>

            <Button
              type="button"
              variant={person.isFollowing ? 'secondary' : 'primary'}
              size="sm"
              onClick={() => onToggleFollow(person.id)}
              className="shrink-0"
            >
              {person.isFollowing ? 'Following' : 'Follow'}
            </Button>
          </div>
        ))}
      </div>
    </Card>
  );
}
