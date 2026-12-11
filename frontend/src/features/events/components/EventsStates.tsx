import { Button, Card } from '@/components/common';

export function EventsLoadingSkeleton() {
  return (
    <div aria-label="Loading events" aria-busy="true" className="flex flex-col gap-md">
      <Card padding="lg" className="grid grid-cols-1 md:grid-cols-[240px_1fr] gap-lg animate-pulse">
        <div className="w-full h-44 rounded bg-light-surface-hover dark:bg-dark-surface-hover" />
        <div className="flex flex-col gap-sm">
          <div className="h-5 w-32 rounded bg-light-surface-hover dark:bg-dark-surface-hover" />
          <div className="h-6 w-3/4 rounded bg-light-surface-hover dark:bg-dark-surface-hover" />
          <div className="h-4 w-full rounded bg-light-surface-hover dark:bg-dark-surface-hover" />
          <div className="h-9 w-48 rounded bg-light-surface-hover dark:bg-dark-surface-hover mt-xs" />
        </div>
      </Card>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-md">
        {[1, 2].map((idx) => (
          <Card key={idx} padding="lg" className="flex flex-col gap-sm animate-pulse">
            <div className="h-5 w-48 rounded bg-light-surface-hover dark:bg-dark-surface-hover" />
            <div className="h-4 w-full rounded bg-light-surface-hover dark:bg-dark-surface-hover" />
            <div className="h-8 w-full rounded bg-light-surface-hover dark:bg-dark-surface-hover" />
          </Card>
        ))}
      </div>
    </div>
  );
}

export interface EventsErrorStateProps {
  message: string;
  onRetry: () => void;
}

export function EventsErrorState({ message, onRetry }: EventsErrorStateProps) {
  return (
    <Card as="section" role="alert" padding="lg" className="flex flex-col items-start gap-sm">
      <div className="flex items-center gap-sm text-alert">
        <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
          error_outline
        </span>
        <h2 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
          Unable to load events
        </h2>
      </div>
      <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
        {message}
      </p>
      <Button type="button" variant="primary" size="sm" onClick={onRetry}>
        Try again
      </Button>
    </Card>
  );
}

export interface EventsEmptyStateProps {
  hasFilters: boolean;
  onClearFilters: () => void;
  onHostEvent?: () => void;
}

export function EventsEmptyState({
  hasFilters,
  onClearFilters,
  onHostEvent,
}: EventsEmptyStateProps) {
  return (
    <Card as="section" padding="lg" className="flex flex-col items-start gap-sm">
      <div className="flex items-center gap-sm">
        <span
          className="material-symbols-outlined text-[22px] text-light-primary dark:text-dark-primary"
          aria-hidden="true"
        >
          event
        </span>
        <h2 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
          {hasFilters ? 'No matching events found' : 'No upcoming events scheduled'}
        </h2>
      </div>
      <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
        {hasFilters
          ? 'No events matched your search, category, or province filter. Clear filters to view all nationwide events.'
          : 'There are no scheduled events yet. Host an event to organize a local meetup or civic gathering.'}
      </p>
      <div className="flex flex-wrap items-center gap-sm">
        {hasFilters ? (
          <Button type="button" variant="secondary" size="sm" onClick={onClearFilters}>
            Clear filters
          </Button>
        ) : null}
        {!hasFilters && onHostEvent ? (
          <Button type="button" variant="primary" size="sm" onClick={onHostEvent}>
            Host Event
          </Button>
        ) : null}
      </div>
    </Card>
  );
}
