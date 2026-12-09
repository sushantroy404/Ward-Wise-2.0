import { Link } from 'react-router-dom';
import { Button, Card } from '@/components/common';
import { ROUTES } from '@/app/routes';

export function ProfileLoadingSkeleton() {
  return (
    <div aria-label="Loading profile" aria-busy="true" className="flex flex-col gap-md">
      <Card padding="none" className="overflow-hidden animate-pulse">
        <div className="w-full h-44 bg-light-surface-hover dark:bg-dark-surface-hover" />
        <div className="p-lg flex items-end gap-md -mt-10">
          <div className="w-24 h-24 rounded-full bg-light-outline dark:bg-dark-outline border-4 border-light-surface-container dark:border-dark-surface-container" />
          <div className="flex flex-col gap-xs pb-xs">
            <div className="h-5 w-44 rounded bg-light-surface-hover dark:bg-dark-surface-hover" />
            <div className="h-3.5 w-60 rounded bg-light-surface-hover dark:bg-dark-surface-hover" />
          </div>
        </div>
      </Card>
      <Card padding="lg" className="h-36 animate-pulse" >
        <div className="h-4 w-3/4 rounded bg-light-surface-hover dark:bg-dark-surface-hover" />
      </Card>
    </div>
  );
}

export interface ProfileErrorStateProps {
  message: string;
  onRetry: () => void;
}

export function ProfileErrorState({ message, onRetry }: ProfileErrorStateProps) {
  return (
    <Card as="section" role="alert" padding="lg" className="flex flex-col items-start gap-sm">
      <div className="flex items-center gap-sm text-alert">
        <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
          person_off
        </span>
        <h1 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
          Unable to load profile
        </h1>
      </div>
      <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
        {message}
      </p>
      <div className="flex items-center gap-sm">
        <Button variant="primary" size="sm" onClick={onRetry}>
          Try again
        </Button>
        <Link
          to={ROUTES.home}
          className="font-label text-label-md text-light-primary dark:text-dark-primary hover:underline"
        >
          Back to Home Feed
        </Link>
      </div>
    </Card>
  );
}
