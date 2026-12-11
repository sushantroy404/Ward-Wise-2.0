import { Button, Card } from '@/components/common';

export function CommunitiesLoadingSkeleton() {
  return (
    <div
      aria-label="Loading communities"
      aria-busy="true"
      className="grid grid-cols-1 md:grid-cols-2 gap-md"
    >
      {[1, 2, 3, 4].map((idx) => (
        <Card key={idx} padding="none" className="overflow-hidden animate-pulse">
          <div className="w-full h-36 bg-light-surface-hover dark:bg-dark-surface-hover" />
          <div className="p-lg flex flex-col gap-sm">
            <div className="flex items-center justify-between gap-sm">
              <div className="h-5 w-44 rounded bg-light-surface-hover dark:bg-dark-surface-hover" />
              <div className="h-5 w-16 rounded bg-light-surface-hover dark:bg-dark-surface-hover" />
            </div>
            <div className="h-4 w-full rounded bg-light-surface-hover dark:bg-dark-surface-hover" />
            <div className="h-4 w-3/4 rounded bg-light-surface-hover dark:bg-dark-surface-hover" />
            <div className="h-9 w-full rounded bg-light-surface-hover dark:bg-dark-surface-hover mt-xs" />
          </div>
        </Card>
      ))}
    </div>
  );
}

export interface CommunitiesErrorStateProps {
  message: string;
  onRetry: () => void;
}

export function CommunitiesErrorState({ message, onRetry }: CommunitiesErrorStateProps) {
  return (
    <Card
      as="section"
      role="alert"
      padding="lg"
      className="flex flex-col items-start gap-sm"
    >
      <div className="flex items-center gap-sm text-alert">
        <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
          error_outline
        </span>
        <h2 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
          Unable to load communities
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

export interface CommunitiesEmptyStateProps {
  hasFilters: boolean;
  onClearFilters: () => void;
  onCreateCommunity?: () => void;
}

export function CommunitiesEmptyState({
  hasFilters,
  onClearFilters,
  onCreateCommunity,
}: CommunitiesEmptyStateProps) {
  return (
    <Card as="section" padding="lg" className="flex flex-col items-start gap-sm">
      <div className="flex items-center gap-sm">
        <span
          className="material-symbols-outlined text-[22px] text-light-primary dark:text-dark-primary"
          aria-hidden="true"
        >
          groups
        </span>
        <h2 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
          {hasFilters ? 'No matching communities found' : 'No communities available yet'}
        </h2>
      </div>
      <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
        {hasFilters
          ? 'Try adjusting your search keywords, category, or province filter to see more groups across Nepal.'
          : 'Be the first to start a local or topic-based community in this session.'}
      </p>
      <div className="flex flex-wrap items-center gap-sm">
        {hasFilters ? (
          <Button type="button" variant="secondary" size="sm" onClick={onClearFilters}>
            Clear filters
          </Button>
        ) : null}
        {!hasFilters && onCreateCommunity ? (
          <Button type="button" variant="primary" size="sm" onClick={onCreateCommunity}>
            Create Community
          </Button>
        ) : null}
      </div>
    </Card>
  );
}
