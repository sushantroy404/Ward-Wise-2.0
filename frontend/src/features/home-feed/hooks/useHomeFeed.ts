import { useContext } from 'react';
import { HomeFeedContext, type HomeFeedContextValue } from '../home-feed-context';

export function useHomeFeed(): HomeFeedContextValue {
  const ctx = useContext(HomeFeedContext);
  if (!ctx) {
    throw new Error('useHomeFeed must be used within a HomeFeedProvider');
  }
  return ctx;
}
