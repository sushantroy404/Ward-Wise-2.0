import type { PostData } from '@/types/common';
import type { Community } from '@/features/communities';

export type ExploreCategory =
  | 'all'
  | 'civic-roads'
  | 'local-economy'
  | 'education'
  | 'heritage-culture'
  | 'environment';

export interface ExploreComment {
  id: string;
  authorName: string;
  authorAvatarUrl?: string;
  createdAtLabel: string;
  text: string;
}

export interface ExplorePost extends PostData {
  category: Exclude<ExploreCategory, 'all'>;
  province: string;
  comments: ExploreComment[];
  geminiSummary?: string;
}

export interface TrendingDiscussion {
  id: string;
  topicLabel: string;
  title: string;
  meta: string;
  category: Exclude<ExploreCategory, 'all'>;
  province: string;
  targetTo: string;
}

export interface ExplorePerson {
  id: string;
  name: string;
  roleLabel: string;
  locationLabel: string;
  province: string;
  category: Exclude<ExploreCategory, 'all'>;
  avatarUrl?: string;
  isOnline?: boolean;
  isFollowing: boolean;
  profileTo: string;
}

export interface ExplorePayload {
  trending: TrendingDiscussion[];
  posts: ExplorePost[];
  communities: Community[];
  people: ExplorePerson[];
}

export interface ExploreAdapter {
  readonly isMock: boolean;
  fetchExplore: () => Promise<ExplorePayload>;
  toggleCommunityMembership: (community: Community) => Promise<Community>;
}

export const EXPLORE_CATEGORY_LABELS: Record<ExploreCategory, string> = {
  all: 'All Nepal',
  'civic-roads': 'Civic & Roads',
  'local-economy': 'Local Economy',
  education: 'Education',
  'heritage-culture': 'Heritage & Culture',
  environment: 'Environment',
};
