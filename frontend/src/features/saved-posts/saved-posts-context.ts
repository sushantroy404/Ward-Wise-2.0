import { createContext } from 'react';
import type { SavedCollection, SavedPostItem } from './types';

export interface SavedPostsContextValue {
  items: SavedPostItem[];
  collections: SavedCollection[];
  selectedCollectionId: string;
  searchQuery: string;
  isLoading: boolean;
  error: string | null;
  setSelectedCollectionId: (collectionId: string) => void;
  setSearchQuery: (query: string) => void;
  reload: () => Promise<void>;
  unsaveItem: (savedItemId: string) => void;
  createCollection: (name: string) => void;
  toggleLikeSavedPost: (savedItemId: string) => void;
  incrementShareSavedPost: (savedItemId: string) => void;
}

export const SavedPostsContext = createContext<SavedPostsContextValue | undefined>(undefined);
