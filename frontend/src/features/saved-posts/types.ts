import type { PostData } from '@/types/common';

export interface SavedCollection {
  id: string;
  name: string;
}

export interface SavedPostItem {
  id: string;
  collectionId: string;
  collectionName: string;
  savedAtLabel: string;
  originalTo: string;
  post: PostData;
}

export interface SavedPostsPayload {
  items: SavedPostItem[];
  collections: SavedCollection[];
}

export interface SavedPostsAdapter {
  readonly isMock: boolean;
  fetchSavedPosts: () => Promise<SavedPostsPayload>;
}
