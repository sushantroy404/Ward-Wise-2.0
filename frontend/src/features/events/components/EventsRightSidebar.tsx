import { Card } from '@/components/common';
import type { WardEvent } from '../types';

export interface EventsRightSidebarProps {
  myUpcomingEvents: WardEvent[];
  onSelectEvent: (eventId: string) => void;
}

export function EventsRightSidebar({
  myUpcomingEvents,
  onSelectEvent,
}: EventsRightSidebarProps) {
  return (
    <Card
      as="section"
      aria-label="Your upcoming events"
      variant="elevated"
      padding="md"
      className="flex flex-col gap-sm"
    >
      <h2 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
        Your upcoming events
      </h2>

      {myUpcomingEvents.length > 0 ? (
        <ul className="flex flex-col gap-xs">
          {myUpcomingEvents.map((eventItem) => (
            <li key={eventItem.id}>
              <button
                type="button"
                onClick={() => onSelectEvent(eventItem.id)}
                className="w-full text-left p-sm rounded bg-light-surface-hover dark:bg-dark-surface-hover border border-light-outline dark:border-dark-outline hover:bg-light-outline/60 dark:hover:bg-dark-outline transition-colors duration-state-change flex items-center gap-sm"
              >
                <div className="w-10 h-10 rounded bg-light-primary-container text-light-on-primary-container dark:bg-dark-primary-container dark:text-dark-on-primary-container flex flex-col items-center justify-center shrink-0">
                  <span className="font-body text-body-md-strong leading-none tabular-nums">
                    {eventItem.day}
                  </span>
                  <span className="font-label text-label-xs uppercase leading-none">
                    {eventItem.month}
                  </span>
                </div>

                <div className="min-w-0 flex-1">
                  <p className="font-body text-body-md-strong text-light-on-surface dark:text-dark-on-surface truncate">
                    {eventItem.title}
                  </p>
                  <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant truncate">
                    {eventItem.rsvpStatus === 'going' ? 'Going' : 'Interested'} ·{' '}
                    {eventItem.startTime}
                  </p>
                </div>
              </button>
            </li>
          ))}
        </ul>
      ) : (
        <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
          Mark any event as Going or Interested to keep track of it here.
        </p>
      )}
    </Card>
  );
}
