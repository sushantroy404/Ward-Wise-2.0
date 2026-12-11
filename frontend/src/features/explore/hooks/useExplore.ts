import { useContext } from 'react';
import { ExploreContext, type ExploreContextValue } from '../explore-context';

export function useExplore(): ExploreContextValue {
  const ctx = useContext(ExploreContext);
  if (!ctx) {
    throw new Error('useExplore must be used within an ExploreProvider');
  }
  return ctx;
}
