import { Link } from 'react-router-dom';
import { ROUTES } from '@/app/routes';
import { Button, Card } from '@/components/common';
import {
  EVENT_CATEGORY_LABELS,
  type EventRsvpStatus,
  type WardEvent,
} from '../types';

export interface EventCardProps {
  event: WardEvent;
  onRsvpChange: (event: WardEvent, nextStatus: EventRsvpStatus) => void;
  onOpenDetail: (event: WardEvent) => void;
  onShare: (event: WardEvent) => void;
}

export function EventCard({
  event,
  onRsvpChange,
  onOpenDetail,
  onShare,
}: EventCardProps) {
  const isGoing = event.rsvpStatus === 'going';
  const isInterested = event.rsvpStatus === 'interested';

  return (
    <Card
      as="article"
      variant="elevated"
      padding="lg"
      className="flex flex-col justify-between gap-sm"
    >
      <div className="flex flex-col gap-sm">
        <div className="flex items-start gap-md">
          <div className="w-12 h-12 rounded bg-light-surface-hover dark:bg-dark-surface-hover border border-light-outline dark:border-dark-outline flex flex-col items-center justify-center shrink-0">
            <span className="font-body text-body-md-strong text-light-on-surface dark:text-dark-on-surface leading-none tabular-nums">
              {event.day}
            </span>
            <span className="font-label text-label-xs text-light-on-surface-variant dark:text-dark-on-surface-variant uppercase">
              {event.month}
            </span>
          </div>

          <div className="min-w-0 flex-1">
            <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant truncate">
              {event.startTime} · {event.venue}, {event.locationLabel}
            </p>
            <button
              type="button"
              onClick={() => onOpenDetail(event)}
              className="text-left font-title text-title-md text-light-on-surface dark:text-dark-on-surface hover:text-light-primary dark:hover:text-dark-primary transition-colors duration-state-change leading-snug"
            >
              {event.title}
            </button>
            <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant mt-xs">
              {event.organizerName} · {event.goingCount} going · {event.interestedCount}{' '}
              interested
            </p>
          </div>
        </div>

        <p className="font-body text-body-sm text-light-on-surface dark:text-dark-on-surface line-clamp-2 text-pretty">
          {event.description}
        </p>

        <div className="flex flex-wrap items-center gap-xs">
          <span className="px-sm py-0.5 rounded-full bg-light-surface-hover dark:bg-dark-surface-hover border border-light-outline dark:border-dark-outline font-label text-label-xs text-light-on-surface dark:text-dark-on-surface">
            {EVENT_CATEGORY_LABELS[event.category]}
          </span>
          <span className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
            {event.province}
          </span>
          {event.community ? (
            <>
              <span aria-hidden="true" className="text-light-on-surface-variant">
                ·
              </span>
              <Link
                to={`${ROUTES.communities}/${event.community.slug}`}
                className="font-label text-label-xs text-light-primary dark:text-dark-primary hover:underline truncate"
              >
                {event.community.name}
              </Link>
            </>
          ) : null}
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-xs pt-sm border-t border-light-outline dark:border-dark-outline">
        <Button
          type="button"
          variant={isGoing ? 'primary' : 'subtle'}
          size="sm"
          aria-pressed={isGoing}
          onClick={() => onRsvpChange(event, isGoing ? 'none' : 'going')}
          className="flex-1"
        >
          {isGoing ? 'Going' : 'Go'}
        </Button>

        <Button
          type="button"
          variant={isInterested ? 'primary' : 'secondary'}
          size="sm"
          aria-pressed={isInterested}
          onClick={() => onRsvpChange(event, isInterested ? 'none' : 'interested')}
          className="flex-1"
        >
          {isInterested ? 'Interested ✓' : 'Interested'}
        </Button>

        <Button
          type="button"
          variant="ghost"
          size="sm"
          onClick={() => onOpenDetail(event)}
        >
          Details
        </Button>

        <Button
          type="button"
          variant="ghost"
          size="sm"
          aria-label={`Share ${event.title}`}
          onClick={() => onShare(event)}
        >
          Share
        </Button>
      </div>
    </Card>
  );
}
