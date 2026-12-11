import { createContext } from 'react';
import type { Community } from '@/features/communities';
import type {
  ExploreCategory,
  ExplorePerson,
  ExplorePost,
  TrendingDiscussion,
} from './types';

export interface ExploreContextValue {
  trending: TrendingDiscussion[];
  posts: ExplorePost[];
  communities: Community[];
  people: ExplorePerson[];
  filteredTrending: TrendingDiscussion[];
  filteredPosts: ExplorePost[];
  filteredCommunities: Community[];
  filteredPeople: ExplorePerson[];
  provinces: string[];
  isLoading: boolean;
  error: string | null;
  searchQuery: string;
  selectedCategory: ExploreCategory;
  selectedProvince: string;
  hasActiveFilters: boolean;
  hasAnyResults: boolean;
  setSearchQuery: (query: string) => void;
  setSelectedCategory: (category: ExploreCategory) => void;
  setSelectedProvince: (province: string) => void;
  clearFilters: () => void;
  reload: () => Promise<void>;
  toggleCommunityMembership: (community: Community) => Promise<void>;
  toggleFollowPerson: (personId: string) => void;
  toggleLikePost: (postId: string) => void;
  toggleSavePost: (postId: string) => void;
  incrementSharePost: (postId: string) => void;
  addCommentToPost: (
    postId: string,
    authorName: string,
    text: string,
    authorAvatarUrl?: string,
  ) => void;
}

export const ExploreContext = createContext<ExploreContextValue | null>(null);
