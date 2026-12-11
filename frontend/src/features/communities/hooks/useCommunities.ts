import { useContext } from 'react';
import { CommunitiesContext, type CommunitiesContextValue } from '../communities-context';

export function useCommunities(): CommunitiesContextValue {
  const ctx = useContext(CommunitiesContext);
  if (!ctx) {
    throw new Error('useCommunities must be used within a CommunitiesProvider');
  }
  return ctx;
}
