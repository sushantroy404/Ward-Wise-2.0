import { Button, Card } from '@/components/common';

export function ExploreLoadingSkeleton() {
  return (
    <div aria-label="Loading explore" aria-busy="true" className="flex flex-col gap-md">
      <Card padding="lg" className="flex flex-col gap-sm animate-pulse">
        <div className="h-5 w-44 rounded bg-light-surface-hover dark:bg-dark-surface-hover" />
        <div className="grid grid-cols-1 md:grid-cols-3 gap-sm">
          {[1, 2, 3].map((idx) => (
            <div
              key={idx}
              className="h-24 rounded bg-light-surface-hover dark:bg-dark-surface-hover"
            />
          ))}
        </div>
      </Card>
      <Card padding="lg" className="flex flex-col gap-sm animate-pulse">
        <div className="h-4 w-48 rounded bg-light-surface-hover dark:bg-dark-surface-hover" />
        <div className="h-24 w-full rounded bg-light-surface-hover dark:bg-dark-surface-hover" />
      </Card>
    </div>
  );
}

export interface ExploreErrorStateProps {
  message: string;
  onRetry: () => void;
}

export function ExploreErrorState({ message, onRetry }: ExploreErrorStateProps) {
  return (
    <Card as="section" role="alert" padding="lg" className="flex flex-col items-start gap-sm">
      <div className="flex items-center gap-sm text-alert">
        <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
          error_outline
        </span>
        <h2 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
          Unable to load Explore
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

export interface ExploreEmptyStateProps {
  hasFilters: boolean;
  onClearFilters: () => void;
}

export function ExploreEmptyState({ hasFilters, onClearFilters }: ExploreEmptyStateProps) {
  return (
    <Card as="section" padding="lg" className="flex flex-col items-start gap-sm">
      <div className="flex items-center gap-sm">
        <span
          className="material-symbols-outlined text-[22px] text-light-primary dark:text-dark-primary"
          aria-hidden="true"
        >
          explore
        </span>
        <h2 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
          {hasFilters ? 'No matching Explore results' : 'Nothing to explore yet'}
        </h2>
      </div>
      <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
        {hasFilters
          ? 'No trending topics, posts, communities, or people matched your current filters. Reset filters to view nationwide highlights.'
          : 'Check back soon for nationwide discussions and community highlights across Nepal.'}
      </p>
      {hasFilters ? (
        <Button type="button" variant="secondary" size="sm" onClick={onClearFilters}>
          Reset filters
        </Button>
      ) : null}
    </Card>
  );
}
