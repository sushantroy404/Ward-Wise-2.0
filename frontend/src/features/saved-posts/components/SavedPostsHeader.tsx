import { Card, Input } from '@/components/common';
import { cn } from '@/lib/cn';
import type { SavedCollection, SavedPostItem } from '../types';

export interface SavedPostsHeaderProps {
  items: SavedPostItem[];
  collections: SavedCollection[];
  selectedCollectionId: string;
  onSelectCollection: (collectionId: string) => void;
  searchQuery: string;
  onSearchChange: (query: string) => void;
}

export function SavedPostsHeader({
  items,
  collections,
  selectedCollectionId,
  onSelectCollection,
  searchQuery,
  onSearchChange,
}: SavedPostsHeaderProps) {
  const countForCollection = (collectionId: string) =>
    items.filter((item) => item.collectionId === collectionId).length;

  return (
    <Card as="section" padding="lg" className="flex flex-col gap-sm">
      <div className="flex flex-wrap items-center justify-between gap-md">
        <div>
          <h1 className="font-title text-title-lg text-light-on-surface dark:text-dark-on-surface">
            Saved Posts
          </h1>
          <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
            {items.length} bookmarked {items.length === 1 ? 'post' : 'posts'} organized into
            collections (session only).
          </p>
        </div>

        <Input
          type="search"
          label="Filter saved posts"
          hideLabel
          leftIcon="search"
          shape="pill"
          inputSize="md"
          value={searchQuery}
          onChange={(event) => onSearchChange(event.target.value)}
          placeholder="Filter saved posts..."
          containerClassName="w-full sm:w-64"
        />
      </div>

      <div className="flex flex-wrap gap-xs" role="tablist" aria-label="Saved collections filter">
        <button
          type="button"
          role="tab"
          aria-selected={selectedCollectionId === 'all'}
          onClick={() => onSelectCollection('all')}
          className={cn(
            'px-md py-xs rounded-full font-label text-label-md transition-colors duration-state-change',
            selectedCollectionId === 'all'
              ? 'bg-light-primary text-light-on-primary dark:bg-dark-primary dark:text-dark-on-primary'
              : 'bg-light-surface-hover border border-light-outline text-light-on-surface hover:bg-light-outline dark:bg-dark-surface-hover dark:border-dark-outline dark:text-dark-on-surface dark:hover:bg-dark-outline',
          )}
        >
          All Saved ({items.length})
        </button>

        {collections.map((collection) => {
          const active = selectedCollectionId === collection.id;
          return (
            <button
              key={collection.id}
              type="button"
              role="tab"
              aria-selected={active}
              onClick={() => onSelectCollection(collection.id)}
              className={cn(
                'px-md py-xs rounded-full font-label text-label-md transition-colors duration-state-change',
                active
                  ? 'bg-light-primary text-light-on-primary dark:bg-dark-primary dark:text-dark-on-primary'
                  : 'bg-light-surface-hover border border-light-outline text-light-on-surface hover:bg-light-outline dark:bg-dark-surface-hover dark:border-dark-outline dark:text-dark-on-surface dark:hover:bg-dark-outline',
              )}
            >
              {collection.name} ({countForCollection(collection.id)})
            </button>
          );
        })}
      </div>
    </Card>
  );
}
