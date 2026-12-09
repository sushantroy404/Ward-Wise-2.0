import { Button, Card } from '@/components/common';

export function FeedLoadingSkeleton() {
  return (
    <div aria-label="Loading feed" aria-busy="true" className="flex flex-col gap-md">
      {[1, 2].map((idx) => (
        <Card key={idx} padding="lg" className="flex flex-col gap-sm animate-pulse">
          <div className="flex items-center gap-sm">
            <div className="w-9 h-9 rounded-full bg-light-surface-hover dark:bg-dark-surface-hover" />
            <div className="flex-1 flex flex-col gap-xs">
              <div className="h-3.5 w-40 rounded bg-light-surface-hover dark:bg-dark-surface-hover" />
              <div className="h-3 w-28 rounded bg-light-surface-hover dark:bg-dark-surface-hover" />
            </div>
          </div>
          <div className="h-4 w-full rounded bg-light-surface-hover dark:bg-dark-surface-hover" />
          <div className="h-4 w-4/5 rounded bg-light-surface-hover dark:bg-dark-surface-hover" />
          <div className="h-32 w-full rounded bg-light-surface-hover dark:bg-dark-surface-hover" />
        </Card>
      ))}
    </div>
  );
}

export interface FeedErrorStateProps {
  message: string;
  onRetry: () => void;
}

export function FeedErrorState({ message, onRetry }: FeedErrorStateProps) {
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
          Unable to load feed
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

export interface FeedEmptyStateProps {
  title: string;
  description: string;
  actionLabel?: string;
  onAction?: () => void;
}

export function FeedEmptyState({
  title,
  description,
  actionLabel,
  onAction,
}: FeedEmptyStateProps) {
  return (
    <Card as="section" padding="lg" className="flex flex-col items-start gap-sm">
      <div className="flex items-center gap-sm">
        <span
          className="material-symbols-outlined text-[22px] text-light-primary dark:text-dark-primary"
          aria-hidden="true"
        >
          forum
        </span>
        <h2 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
          {title}
        </h2>
      </div>
      <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
        {description}
      </p>
      {actionLabel && onAction ? (
        <Button variant="secondary" size="sm" onClick={onAction}>
          {actionLabel}
        </Button>
      ) : null}
    </Card>
  );
}
