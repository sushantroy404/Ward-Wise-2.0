import { Link } from 'react-router-dom';
import { ROUTES } from '@/app/routes';
import { Button, Card } from '@/components/common';
import type { EventRsvpStatus, WardEvent } from '../types';

export interface FeaturedEventCardProps {
  event: WardEvent;
  onRsvpChange: (event: WardEvent, nextStatus: EventRsvpStatus) => void;
  onOpenDetail: (event: WardEvent) => void;
}

export function FeaturedEventCard({
  event,
  onRsvpChange,
  onOpenDetail,
}: FeaturedEventCardProps) {
  const isGoing = event.rsvpStatus === 'going';
  const isInterested = event.rsvpStatus === 'interested';

  return (
    <Card
      as="article"
      aria-label="Featured event"
      variant="elevated"
      padding="lg"
      className="grid grid-cols-1 md:grid-cols-[240px_1fr] gap-lg items-center"
    >
      <img
        src={event.coverImageUrl}
        alt={event.title}
        className="w-full h-44 object-cover rounded border border-light-outline dark:border-dark-outline bg-light-surface-hover dark:bg-dark-surface-hover"
      />

      <div className="flex flex-col gap-sm min-w-0">
        <div className="flex flex-wrap items-center gap-sm">
          <span className="px-sm py-0.5 rounded bg-light-primary-container text-light-on-primary-container dark:bg-dark-primary-container dark:text-dark-on-primary-container font-label text-label-xs uppercase tracking-wider">
            Featured · {event.month} {event.day}
          </span>
          {event.community ? (
            <Link
              to={`${ROUTES.communities}/${event.community.slug}`}
              className="font-body text-body-sm text-light-primary dark:text-dark-primary hover:underline"
            >
              {event.community.name}
            </Link>
          ) : null}
        </div>

        <h2 className="font-title text-title-lg text-light-on-surface dark:text-dark-on-surface text-balance">
          {event.title}
        </h2>

        <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
          {event.startTime} – {event.endTime} · {event.venue}, {event.locationLabel} · Organized
          by {event.organizerName}
        </p>

        <div className="flex flex-wrap items-center gap-sm pt-xs">
          <Button
            type="button"
            variant={isGoing ? 'primary' : 'subtle'}
            size="md"
            aria-pressed={isGoing}
            onClick={() => onRsvpChange(event, isGoing ? 'none' : 'going')}
            leftIcon={
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
                {isGoing ? 'check_circle' : 'event_available'}
              </span>
            }
          >
            Going · {event.goingCount}
          </Button>

          <Button
            type="button"
            variant={isInterested ? 'primary' : 'secondary'}
            size="md"
            aria-pressed={isInterested}
            onClick={() => onRsvpChange(event, isInterested ? 'none' : 'interested')}
            leftIcon={
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
                {isInterested ? 'star' : 'star_outline'}
              </span>
            }
          >
            Interested · {event.interestedCount}
          </Button>

          <Button
            type="button"
            variant="ghost"
            size="md"
            onClick={() => onOpenDetail(event)}
          >
            Event details
          </Button>
        </div>
      </div>
    </Card>
  );
}
