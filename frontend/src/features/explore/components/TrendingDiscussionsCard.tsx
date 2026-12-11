import { Link } from 'react-router-dom';
import { Card } from '@/components/common';
import type { TrendingDiscussion } from '../types';

export interface TrendingDiscussionsCardProps {
  items: TrendingDiscussion[];
}

export function TrendingDiscussionsCard({ items }: TrendingDiscussionsCardProps) {
  if (items.length === 0) return null;

  return (
    <Card
      as="section"
      aria-label="Trending discussions"
      variant="elevated"
      padding="lg"
      className="flex flex-col gap-sm"
    >
      <div className="flex items-center justify-between gap-sm">
        <div className="flex items-center gap-xs">
          <span
            className="material-symbols-outlined text-[20px] text-light-primary dark:text-dark-primary"
            aria-hidden="true"
          >
            trending_up
          </span>
          <h2 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
            Trending discussions
          </h2>
        </div>
        <span className="font-label text-label-xs text-light-primary dark:text-dark-primary uppercase tracking-wider">
          Updated 10m ago
        </span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-sm">
        {items.map((item) => (
          <Link
            key={item.id}
            to={item.targetTo}
            className="p-sm rounded bg-light-surface-hover/70 dark:bg-dark-surface-hover border border-light-outline dark:border-dark-outline hover:bg-light-surface-hover dark:hover:bg-dark-outline transition-colors duration-state-change flex flex-col justify-between gap-xs"
          >
            <div className="flex flex-col gap-xs">
              <span className="font-label text-label-xs text-light-primary dark:text-dark-primary uppercase">
                {item.topicLabel}
              </span>
              <p className="font-body text-body-md-strong text-light-on-surface dark:text-dark-on-surface text-balance">
                {item.title}
              </p>
            </div>
            <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
              {item.meta}
            </p>
          </Link>
        ))}
      </div>
    </Card>
  );
}
