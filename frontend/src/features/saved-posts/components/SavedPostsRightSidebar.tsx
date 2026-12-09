import { useState, type FormEvent } from 'react';
import { Button, Card, Input } from '@/components/common';
import { cn } from '@/lib/cn';
import type { SavedCollection, SavedPostItem } from '../types';

export interface SavedPostsRightSidebarProps {
  items: SavedPostItem[];
  collections: SavedCollection[];
  selectedCollectionId: string;
  onSelectCollection: (collectionId: string) => void;
  onCreateCollection: (name: string) => void;
}

export function SavedPostsRightSidebar({
  items,
  collections,
  selectedCollectionId,
  onSelectCollection,
  onCreateCollection,
}: SavedPostsRightSidebarProps) {
  const [creating, setCreating] = useState(false);
  const [collectionName, setCollectionName] = useState('');

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!collectionName.trim()) return;
    onCreateCollection(collectionName);
    setCollectionName('');
    setCreating(false);
  };

  return (
    <Card as="section" aria-label="Collections" padding="md" className="flex flex-col gap-sm">
      <h2 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
        Collections
      </h2>

      <ul className="flex flex-col gap-xs">
        {collections.map((collection) => {
          const count = items.filter((item) => item.collectionId === collection.id).length;
          const active = selectedCollectionId === collection.id;
          return (
            <li key={collection.id}>
              <button
                type="button"
                onClick={() => onSelectCollection(active ? 'all' : collection.id)}
                className={cn(
                  'w-full flex items-center justify-between px-sm py-xs rounded font-body text-body-sm transition-colors duration-state-change',
                  active
                    ? 'bg-light-primary-container text-light-on-primary-container dark:bg-dark-primary-container dark:text-dark-on-primary-container font-semibold'
                    : 'text-light-on-surface dark:text-dark-on-surface hover:bg-light-surface-hover dark:hover:bg-dark-surface-hover',
                )}
              >
                <span className="truncate">{collection.name}</span>
                <span className="font-label text-label-xs text-light-on-surface-variant dark:text-dark-on-surface-variant tabular-nums">
                  {count}
                </span>
              </button>
            </li>
          );
        })}
      </ul>

      {creating ? (
        <form onSubmit={handleSubmit} className="flex flex-col gap-xs pt-xs border-t border-light-outline dark:border-dark-outline">
          <Input
            type="text"
            label="Collection name"
            hideLabel
            shape="rounded"
            inputSize="sm"
            value={collectionName}
            onChange={(event) => setCollectionName(event.target.value)}
            placeholder="Collection name..."
            autoFocus
          />
          <div className="flex items-center justify-end gap-xs">
            <Button type="button" variant="secondary" size="sm" onClick={() => setCreating(false)}>
              Cancel
            </Button>
            <Button type="submit" variant="primary" size="sm" disabled={!collectionName.trim()}>
              Create
            </Button>
          </div>
        </form>
      ) : (
        <Button type="button" variant="primary" fullWidth onClick={() => setCreating(true)}>
          New Collection
        </Button>
      )}
    </Card>
  );
}
