import { Card } from '@/components/common';

export interface RoutePlaceholderProps {
  title: string;
  ownerNote: string;
}

export function RoutePlaceholder({ title, ownerNote }: RoutePlaceholderProps) {
  return (
    <Card variant="default" padding="lg" className="flex flex-col gap-xs">
      <h1 className="font-title text-title-lg text-light-on-surface dark:text-dark-on-surface">
        {title}
      </h1>
      <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
        {ownerNote}
      </p>
    </Card>
  );
}
