import { Link } from 'react-router-dom';
import { ROUTES } from '@/app/routes';
import { Card, UserAvatar } from '@/components/common';
import { cn } from '@/lib/cn';
import type {
  CommunityAnnouncement,
  CommunityEvent,
  CommunityMember,
  CommunityMemberRole,
} from '../types';
import { CommunitySectionEmptyState } from './CommunityDetailStates';

export interface CommunityAnnouncementsTabProps {
  announcements: CommunityAnnouncement[];
  communityName: string;
}

export function CommunityAnnouncementsTab({
  announcements,
  communityName,
}: CommunityAnnouncementsTabProps) {
  if (announcements.length === 0) {
    return (
      <CommunitySectionEmptyState
        icon="campaign"
        title="No announcements yet"
        description={`No official or moderator announcements have been posted in ${communityName} yet.`}
      />
    );
  }

  return (
    <section aria-label="Community announcements" className="flex flex-col gap-md">
      {announcements.map((announcement) => (
        <Card
          key={announcement.id}
          as="article"
          variant="elevated"
          padding="lg"
          className="flex flex-col gap-xs"
        >
          <div className="flex flex-wrap items-center justify-between gap-sm">
            <div className="flex items-center gap-xs text-light-primary dark:text-dark-primary">
              <span
                className={cn(
                  'material-symbols-outlined text-[16px]',
                  announcement.isPinned && 'material-icon-filled',
                )}
                aria-hidden="true"
              >
                {announcement.isPinned ? 'push_pin' : 'campaign'}
              </span>
              <span className="font-label text-label-xs uppercase tracking-wider">
                {announcement.isPinned ? 'Pinned Announcement' : 'Community Announcement'}
              </span>
            </div>

            <span className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
              {announcement.postedAtLabel}
            </span>
          </div>

          <h2 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
            {announcement.title}
          </h2>

          <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant text-pretty">
            {announcement.body}
          </p>

          {announcement.authorName ? (
            <p className="font-label text-label-xs text-light-on-surface-variant dark:text-dark-on-surface-variant pt-xs border-t border-light-outline/60 dark:border-dark-outline/60">
              Posted by {announcement.authorName}
              {announcement.authorRole ? ` · ${announcement.authorRole}` : ''}
            </p>
          ) : null}
        </Card>
      ))}
    </section>
  );
}

const ROLE_LABELS: Record<CommunityMemberRole, string> = {
  admin: 'Admin',
  moderator: 'Moderator',
  member: 'Member',
};

export interface CommunityMembersTabProps {
  members: CommunityMember[];
  communityName: string;
}

export function CommunityMembersTab({
  members,
  communityName,
}: CommunityMembersTabProps) {
  if (members.length === 0) {
    return (
      <CommunitySectionEmptyState
        icon="groups"
        title="No member profiles listed"
        description={`Public member directory entries for ${communityName} will appear here as members opt in.`}
      />
    );
  }

  return (
    <Card as="section" aria-label="Community members" padding="lg" className="flex flex-col gap-md">
      <div className="flex items-center justify-between gap-sm">
        <h2 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
          Members &amp; Stewards
        </h2>
        <span className="font-label text-label-xs text-light-on-surface-variant dark:text-dark-on-surface-variant">
          {members.length} listed
        </span>
      </div>

      <ul className="grid grid-cols-1 sm:grid-cols-2 gap-sm">
        {members.map((member) => (
          <li
            key={member.id}
            className="flex items-center justify-between gap-sm p-sm rounded bg-light-surface-hover/60 dark:bg-dark-surface-hover border border-light-outline dark:border-dark-outline"
          >
            <div className="flex items-center gap-sm min-w-0">
              <UserAvatar
                name={member.name}
                src={member.avatarUrl}
                size="md"
                online={member.isOnline}
              />
              <div className="min-w-0">
                {member.profileTo ? (
                  <Link
                    to={member.profileTo}
                    className="font-body text-body-md-strong text-light-on-surface dark:text-dark-on-surface hover:underline truncate block"
                  >
                    {member.name}
                  </Link>
                ) : (
                  <p className="font-body text-body-md-strong text-light-on-surface dark:text-dark-on-surface truncate">
                    {member.name}
                  </p>
                )}
                <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant truncate">
                  {[member.roleLabel, member.locationLabel, member.joinedAtLabel]
                    .filter(Boolean)
                    .join(' · ')}
                </p>
              </div>
            </div>

            <span
              className={cn(
                'shrink-0 px-sm py-0.5 rounded font-label text-label-xs uppercase tracking-wider',
                member.role === 'member'
                  ? 'bg-light-surface-container dark:bg-dark-surface-container border border-light-outline dark:border-dark-outline text-light-on-surface-variant dark:text-dark-on-surface-variant'
                  : 'bg-light-primary-container text-light-on-primary-container dark:bg-dark-primary-container dark:text-dark-on-primary-container',
              )}
            >
              {ROLE_LABELS[member.role]}
            </span>
          </li>
        ))}
      </ul>
    </Card>
  );
}

export interface CommunityEventsTabProps {
  events: CommunityEvent[];
  communityName: string;
}

export function CommunityEventsTab({ events, communityName }: CommunityEventsTabProps) {
  if (events.length === 0) {
    return (
      <CommunitySectionEmptyState
        icon="event"
        title="No upcoming community events"
        description={`${communityName} has no scheduled meetups right now. Browse nationwide events across Nepal on the Events page.`}
        actionLabel="Browse All Events"
        actionTo={ROUTES.events}
      />
    );
  }

  return (
    <Card as="section" aria-label="Community events" padding="lg" className="flex flex-col gap-md">
      <div className="flex items-center justify-between gap-sm">
        <h2 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
          Upcoming Events
        </h2>
        <Link
          to={ROUTES.events}
          className="font-label text-label-md text-light-primary dark:text-dark-primary hover:underline"
        >
          Browse all events &gt;
        </Link>
      </div>

      <ul className="flex flex-col gap-sm">
        {events.map((eventItem) => (
          <li
            key={eventItem.id}
            className="flex flex-wrap items-center justify-between gap-md p-md rounded bg-light-surface-hover/60 dark:bg-dark-surface-hover border border-light-outline dark:border-dark-outline"
          >
            <div className="flex items-start gap-md min-w-0 flex-1">
              <div className="w-12 h-12 rounded bg-light-surface-container dark:bg-dark-surface-container border border-light-outline dark:border-dark-outline flex flex-col items-center justify-center shrink-0">
                <span className="font-body text-body-md-strong text-light-on-surface dark:text-dark-on-surface leading-none tabular-nums">
                  {eventItem.day}
                </span>
                <span className="font-label text-label-xs text-light-on-surface-variant dark:text-dark-on-surface-variant uppercase">
                  {eventItem.month}
                </span>
              </div>

              <div className="min-w-0">
                <p className="font-body text-body-md-strong text-light-on-surface dark:text-dark-on-surface">
                  {eventItem.title}
                </p>
                <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                  {eventItem.dateTimeLabel} · {eventItem.locationLabel}
                </p>
                <p className="font-label text-label-xs text-light-primary dark:text-dark-primary mt-xs">
                  {eventItem.attendeesCount} going
                </p>
              </div>
            </div>

            <Link
              to={ROUTES.events}
              className="px-md py-xs rounded bg-light-primary-container text-light-on-primary-container dark:bg-dark-primary-container dark:text-dark-on-primary-container font-label text-label-md hover:opacity-90 transition-opacity shrink-0"
            >
              View in Events
            </Link>
          </li>
        ))}
      </ul>
    </Card>
  );
}
