import { useContext } from 'react';
import { SavedPostsContext, type SavedPostsContextValue } from '../saved-posts-context';

export function useSavedPosts(): SavedPostsContextValue {
  const ctx = useContext(SavedPostsContext);
  if (!ctx) {
    throw new Error('useSavedPosts must be used within a SavedPostsProvider');
  }
  return ctx;
}
