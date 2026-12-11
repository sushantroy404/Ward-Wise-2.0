import { Link } from 'react-router-dom';
import { ROUTES } from '@/app/routes';
import { Button, Card } from '@/components/common';

export function CommunityDetailLoadingSkeleton() {
  return (
    <div aria-label="Loading community" aria-busy="true" className="flex flex-col gap-md">
      <Card padding="none" className="overflow-hidden animate-pulse">
        <div className="w-full h-44 bg-light-surface-hover dark:bg-dark-surface-hover" />
        <div className="p-lg flex flex-col gap-sm">
          <div className="h-6 w-56 rounded bg-light-surface-hover dark:bg-dark-surface-hover" />
          <div className="h-4 w-72 rounded bg-light-surface-hover dark:bg-dark-surface-hover" />
          <div className="h-4 w-full rounded bg-light-surface-hover dark:bg-dark-surface-hover" />
        </div>
      </Card>
      <Card padding="lg" className="flex flex-col gap-sm animate-pulse">
        <div className="h-4 w-40 rounded bg-light-surface-hover dark:bg-dark-surface-hover" />
        <div className="h-20 w-full rounded bg-light-surface-hover dark:bg-dark-surface-hover" />
      </Card>
    </div>
  );
}

export interface CommunityDetailErrorStateProps {
  message: string;
  onRetry: () => void;
}

export function CommunityDetailErrorState({
  message,
  onRetry,
}: CommunityDetailErrorStateProps) {
  return (
    <Card as="section" role="alert" padding="lg" className="flex flex-col items-start gap-sm">
      <div className="flex items-center gap-sm text-alert">
        <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
          error_outline
        </span>
        <h1 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
          Unable to load community
        </h1>
      </div>
      <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
        {message}
      </p>
      <div className="flex flex-wrap items-center gap-sm">
        <Button type="button" variant="primary" size="sm" onClick={onRetry}>
          Try again
        </Button>
        <Link
          to={ROUTES.communities}
          className="px-md py-xs rounded bg-light-surface-hover dark:bg-dark-surface-hover border border-light-outline dark:border-dark-outline font-label text-label-md text-light-on-surface dark:text-dark-on-surface hover:bg-light-outline dark:hover:bg-dark-outline transition-colors duration-state-change"
        >
          Back to Communities
        </Link>
      </div>
    </Card>
  );
}

export interface CommunityNotFoundStateProps {
  slug?: string;
}

export function CommunityNotFoundState({ slug }: CommunityNotFoundStateProps) {
  return (
    <Card as="section" padding="lg" className="flex flex-col items-start gap-sm">
      <div className="flex items-center gap-sm">
        <span
          className="material-symbols-outlined text-[22px] text-light-primary dark:text-dark-primary"
          aria-hidden="true"
        >
          search_off
        </span>
        <h1 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
          Community not found
        </h1>
      </div>
      <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
        {slug
          ? `No community matching "${slug}" could be found. It may have been removed or the link may be incorrect.`
          : 'The requested community could not be found.'}
      </p>
      <Link
        to={ROUTES.communities}
        className="inline-flex items-center gap-xs px-md py-xs rounded bg-light-primary text-light-on-primary dark:bg-dark-primary dark:text-dark-on-primary font-label text-label-md hover:opacity-95 transition-opacity"
      >
        <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
          arrow_back
        </span>
        <span>Back to Communities</span>
      </Link>
    </Card>
  );
}

export interface CommunitySectionEmptyStateProps {
  icon: string;
  title: string;
  description: string;
  actionLabel?: string;
  actionTo?: string;
}

export function CommunitySectionEmptyState({
  icon,
  title,
  description,
  actionLabel,
  actionTo,
}: CommunitySectionEmptyStateProps) {
  return (
    <Card as="section" padding="lg" className="flex flex-col items-start gap-sm">
      <div className="flex items-center gap-sm">
        <span
          className="material-symbols-outlined text-[22px] text-light-primary dark:text-dark-primary"
          aria-hidden="true"
        >
          {icon}
        </span>
        <h2 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
          {title}
        </h2>
      </div>
      <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
        {description}
      </p>
      {actionLabel && actionTo ? (
        <Link
          to={actionTo}
          className="px-md py-xs rounded bg-light-surface-hover dark:bg-dark-surface-hover border border-light-outline dark:border-dark-outline font-label text-label-md text-light-on-surface dark:text-dark-on-surface hover:bg-light-outline dark:hover:bg-dark-outline transition-colors duration-state-change"
        >
          {actionLabel}
        </Link>
      ) : null}
    </Card>
  );
}
