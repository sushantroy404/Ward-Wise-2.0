import { useEffect } from 'react';
import { Link } from 'react-router-dom';
import { ROUTES } from '@/app/routes';
import { Button, Card, IconButton } from '@/components/common';
import {
  EVENT_CATEGORY_LABELS,
  type EventRsvpStatus,
  type WardEvent,
} from '../types';

export interface EventDetailModalProps {
  event: WardEvent | null;
  onClose: () => void;
  onRsvpChange: (event: WardEvent, nextStatus: EventRsvpStatus) => void;
  onShare: (event: WardEvent) => void;
}

export function EventDetailModal({
  event,
  onClose,
  onRsvpChange,
  onShare,
}: EventDetailModalProps) {
  useEffect(() => {
    if (!event) return;
    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', handleEscape);
    return () => document.removeEventListener('keydown', handleEscape);
  }, [event, onClose]);

  if (!event) return null;

  const isGoing = event.rsvpStatus === 'going';
  const isInterested = event.rsvpStatus === 'interested';

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="event-detail-title"
      className="fixed inset-0 z-50 flex items-center justify-center p-md bg-black/45 backdrop-blur-xs"
    >
      <div aria-hidden="true" onClick={onClose} className="fixed inset-0" />

      <Card
        variant="elevated"
        padding="none"
        className="relative z-10 w-full max-w-[600px] max-h-[90vh] overflow-y-auto subtle-scrollbar"
      >
        <div className="relative">
          <img
            src={event.coverImageUrl}
            alt={event.title}
            className="w-full h-44 object-cover border-b border-light-outline dark:border-dark-outline"
          />
          <div className="absolute top-sm right-sm">
            <IconButton
              icon="close"
              variant="surface"
              size="sm"
              aria-label="Close event details"
              onClick={onClose}
            />
          </div>
        </div>

        <div className="p-lg flex flex-col gap-md">
          <div className="flex flex-wrap items-center gap-xs">
            <span className="px-sm py-0.5 rounded bg-light-primary-container text-light-on-primary-container dark:bg-dark-primary-container dark:text-dark-on-primary-container font-label text-label-xs uppercase">
              {event.month} {event.day}
            </span>
            <span className="px-sm py-0.5 rounded bg-light-surface-hover dark:bg-dark-surface-hover border border-light-outline dark:border-dark-outline font-label text-label-xs text-light-on-surface-variant dark:text-dark-on-surface-variant">
              {EVENT_CATEGORY_LABELS[event.category]}
            </span>
          </div>

          <h2
            id="event-detail-title"
            className="font-title text-title-lg text-light-on-surface dark:text-dark-on-surface"
          >
            {event.title}
          </h2>

          <p className="font-body text-body-md text-light-on-surface dark:text-dark-on-surface text-pretty">
            {event.description}
          </p>

          <dl className="grid grid-cols-1 sm:grid-cols-2 gap-sm p-md rounded bg-light-surface-hover/70 dark:bg-dark-surface-hover border border-light-outline dark:border-dark-outline font-body text-body-sm">
            <div>
              <dt className="font-label text-label-xs uppercase text-light-on-surface-variant dark:text-dark-on-surface-variant">
                Date &amp; Time
              </dt>
              <dd className="text-light-on-surface dark:text-dark-on-surface mt-0.5">
                {event.dateIso} · {event.startTime} – {event.endTime}
              </dd>
            </div>

            <div>
              <dt className="font-label text-label-xs uppercase text-light-on-surface-variant dark:text-dark-on-surface-variant">
                Venue &amp; Location
              </dt>
              <dd className="text-light-on-surface dark:text-dark-on-surface mt-0.5">
                {event.venue}, {event.locationLabel} ({event.province})
              </dd>
            </div>

            <div>
              <dt className="font-label text-label-xs uppercase text-light-on-surface-variant dark:text-dark-on-surface-variant">
                Organizer
              </dt>
              <dd className="text-light-on-surface dark:text-dark-on-surface mt-0.5">
                {event.organizerName}
                {event.organizerRole ? ` · ${event.organizerRole}` : ''}
              </dd>
            </div>

            {event.community ? (
              <div>
                <dt className="font-label text-label-xs uppercase text-light-on-surface-variant dark:text-dark-on-surface-variant">
                  Associated Community
                </dt>
                <dd className="mt-0.5">
                  <Link
                    to={`${ROUTES.communities}/${event.community.slug}`}
                    onClick={onClose}
                    className="font-label text-label-md text-light-primary dark:text-dark-primary hover:underline"
                  >
                    {event.community.name}
                  </Link>
                </dd>
              </div>
            ) : null}
          </dl>

          <div className="flex flex-wrap items-center justify-between gap-sm pt-sm border-t border-light-outline dark:border-dark-outline">
            <div className="flex flex-wrap items-center gap-xs">
              <Button
                type="button"
                variant={isGoing ? 'primary' : 'subtle'}
                size="md"
                aria-pressed={isGoing}
                onClick={() => onRsvpChange(event, isGoing ? 'none' : 'going')}
              >
                {isGoing ? `Going (${event.goingCount})` : `Going · ${event.goingCount}`}
              </Button>

              <Button
                type="button"
                variant={isInterested ? 'primary' : 'secondary'}
                size="md"
                aria-pressed={isInterested}
                onClick={() => onRsvpChange(event, isInterested ? 'none' : 'interested')}
              >
                {isInterested
                  ? `Interested (${event.interestedCount})`
                  : `Interested · ${event.interestedCount}`}
              </Button>

              {event.rsvpStatus !== 'none' ? (
                <Button
                  type="button"
                  variant="ghost"
                  size="md"
                  onClick={() => onRsvpChange(event, 'none')}
                >
                  Cancel RSVP
                </Button>
              ) : null}
            </div>

            <Button
              type="button"
              variant="secondary"
              size="md"
              onClick={() => onShare(event)}
              leftIcon={
                <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
                  share
                </span>
              }
            >
              Share
            </Button>
          </div>
        </div>
      </Card>
    </div>
  );
}
