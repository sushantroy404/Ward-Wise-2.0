import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react';
import { SavedPostsContext, type SavedPostsContextValue } from './saved-posts-context';
import { savedPostsMockAdapter } from './services/savedPostsMockAdapter';
import type { SavedCollection, SavedPostItem, SavedPostsAdapter } from './types';

export interface SavedPostsProviderProps {
  children: ReactNode;
  adapter?: SavedPostsAdapter;
}

export function SavedPostsProvider({
  children,
  adapter = savedPostsMockAdapter,
}: SavedPostsProviderProps) {
  const [items, setItems] = useState<SavedPostItem[]>([]);
  const [collections, setCollections] = useState<SavedCollection[]>([]);
  const [selectedCollectionId, setSelectedCollectionId] = useState<string>('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const loadSavedPosts = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const payload = await adapter.fetchSavedPosts();
      setItems(payload.items);
      setCollections(payload.collections);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load saved posts.');
    } finally {
      setIsLoading(false);
    }
  }, [adapter]);

  useEffect(() => {
    void loadSavedPosts();
  }, [loadSavedPosts]);

  const unsaveItem = useCallback((savedItemId: string) => {
    setItems((prev) => prev.filter((item) => item.id !== savedItemId));
  }, []);

  const createCollection = useCallback((name: string) => {
    const trimmed = name.trim();
    if (!trimmed) return;
    const slug = trimmed
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/^-|-$/g, '');
    const id = slug || `collection-${Date.now()}`;
    setCollections((prev) => {
      if (prev.some((col) => col.id === id)) return prev;
      return [...prev, { id, name: trimmed }];
    });
  }, []);

  const toggleLikeSavedPost = useCallback((savedItemId: string) => {
    setItems((prev) =>
      prev.map((item) =>
        item.id === savedItemId
          ? {
              ...item,
              post: {
                ...item.post,
                isLiked: !item.post.isLiked,
                likeCount: item.post.isLiked
                  ? Math.max(0, item.post.likeCount - 1)
                  : item.post.likeCount + 1,
              },
            }
          : item,
      ),
    );
  }, []);

  const incrementShareSavedPost = useCallback((savedItemId: string) => {
    setItems((prev) =>
      prev.map((item) =>
        item.id === savedItemId
          ? {
              ...item,
              post: { ...item.post, shareCount: item.post.shareCount + 1 },
            }
          : item,
      ),
    );
  }, []);

  const value = useMemo<SavedPostsContextValue>(
    () => ({
      items,
      collections,
      selectedCollectionId,
      searchQuery,
      isLoading,
      error,
      setSelectedCollectionId,
      setSearchQuery,
      reload: loadSavedPosts,
      unsaveItem,
      createCollection,
      toggleLikeSavedPost,
      incrementShareSavedPost,
    }),
    [
      items,
      collections,
      selectedCollectionId,
      searchQuery,
      isLoading,
      error,
      loadSavedPosts,
      unsaveItem,
      createCollection,
      toggleLikeSavedPost,
      incrementShareSavedPost,
    ],
  );

  return <SavedPostsContext.Provider value={value}>{children}</SavedPostsContext.Provider>;
}
