import { Link } from 'react-router-dom';
import { Button, Card } from '@/components/common';
import { ROUTES } from '@/app/routes';

export function SavedPostsLoadingSkeleton() {
  return (
    <div aria-label="Loading saved posts" aria-busy="true" className="flex flex-col gap-md">
      {[1, 2].map((idx) => (
        <Card key={idx} padding="lg" className="flex flex-col gap-sm animate-pulse">
          <div className="h-4 w-36 rounded bg-light-surface-hover dark:bg-dark-surface-hover" />
          <div className="h-24 w-full rounded bg-light-surface-hover dark:bg-dark-surface-hover" />
        </Card>
      ))}
    </div>
  );
}

export interface SavedPostsErrorStateProps {
  message: string;
  onRetry: () => void;
}

export function SavedPostsErrorState({ message, onRetry }: SavedPostsErrorStateProps) {
  return (
    <Card as="section" role="alert" padding="lg" className="flex flex-col items-start gap-sm">
      <div className="flex items-center gap-sm text-alert">
        <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
          error_outline
        </span>
        <h2 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
          Unable to load saved posts
        </h2>
      </div>
      <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
        {message}
      </p>
      <Button variant="primary" size="sm" onClick={onRetry}>
        Try again
      </Button>
    </Card>
  );
}

export interface SavedPostsEmptyStateProps {
  hasFilters: boolean;
  onResetFilters: () => void;
}

export function SavedPostsEmptyState({
  hasFilters,
  onResetFilters,
}: SavedPostsEmptyStateProps) {
  return (
    <Card as="section" padding="lg" className="flex flex-col items-start gap-sm">
      <div className="flex items-center gap-sm">
        <span
          className="material-symbols-outlined text-[22px] text-light-primary dark:text-dark-primary"
          aria-hidden="true"
        >
          bookmark_border
        </span>
        <h2 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
          {hasFilters ? 'No saved posts match this filter' : 'No saved posts yet'}
        </h2>
      </div>
      <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
        {hasFilters
          ? 'Try selecting All Saved or clearing your search query.'
          : 'Bookmark civic updates or discussions from the feed to revisit them here.'}
      </p>
      {hasFilters ? (
        <Button variant="secondary" size="sm" onClick={onResetFilters}>
          Show all saved posts
        </Button>
      ) : (
        <Link
          to={ROUTES.home}
          className="font-label text-label-md text-light-primary dark:text-dark-primary hover:underline"
        >
          Browse Home Feed &gt;
        </Link>
      )}
    </Card>
  );
}
