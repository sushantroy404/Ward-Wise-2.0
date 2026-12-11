import { createContext } from 'react';
import type {
  Community,
  CommunityCategory,
  CommunityDetailPayload,
  CreateCommunityInput,
} from './types';

export type CategoryFilter = CommunityCategory | 'all';
export type ProvinceFilter = string;

export interface CommunitiesContextValue {
  communities: Community[];
  filteredCommunities: Community[];
  provinces: string[];
  isLoading: boolean;
  error: string | null;
  searchQuery: string;
  selectedCategory: CategoryFilter;
  selectedProvince: ProvinceFilter;
  hasActiveFilters: boolean;
  detail: CommunityDetailPayload | null;
  isDetailLoading: boolean;
  detailError: string | null;
  detailNotFound: boolean;
  setSearchQuery: (query: string) => void;
  setSelectedCategory: (category: CategoryFilter) => void;
  setSelectedProvince: (province: ProvinceFilter) => void;
  clearFilters: () => void;
  reload: () => Promise<void>;
  loadCommunityBySlug: (slug: string) => Promise<void>;
  toggleMembership: (community: Community) => Promise<void>;
  createCommunity: (input: CreateCommunityInput) => Promise<Community>;
  toggleDetailPostLike: (postId: string) => void;
  toggleDetailPostSave: (postId: string) => void;
  incrementDetailPostShare: (postId: string) => void;
  addDetailPostComment: (
    postId: string,
    authorName: string,
    text: string,
    authorAvatarUrl?: string,
  ) => void;
}

export const CommunitiesContext = createContext<CommunitiesContextValue | null>(null);
