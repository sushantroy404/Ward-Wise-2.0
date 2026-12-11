import type { PostData } from '@/types/common';

export type CommunityAccessType = 'public' | 'private' | 'restricted';

export type MembershipStatus = 'not_joined' | 'joined' | 'request_pending';

export type CommunityCategory =
  | 'civic'
  | 'local'
  | 'education'
  | 'technology'
  | 'culture'
  | 'environment';

export type CommunityDetailTab = 'feed' | 'announcements' | 'members' | 'events';

export type CommunityMemberRole = 'admin' | 'moderator' | 'member';

export interface CommunityAdmin {
  id: string;
  name: string;
  role: string;
  avatarUrl?: string;
}

export interface CommunityAnnouncement {
  id: string;
  title: string;
  body: string;
  postedAtLabel: string;
  authorName?: string;
  authorRole?: string;
  isPinned?: boolean;
}

export interface CommunityComment {
  id: string;
  authorName: string;
  authorAvatarUrl?: string;
  createdAtLabel: string;
  text: string;
}

export interface CommunityPost extends PostData {
  comments: CommunityComment[];
}

export interface CommunityMember {
  id: string;
  name: string;
  role: CommunityMemberRole;
  roleLabel?: string;
  locationLabel?: string;
  joinedAtLabel: string;
  avatarUrl?: string;
  isOnline?: boolean;
  profileTo?: string;
}

export interface CommunityEvent {
  id: string;
  day: string;
  month: string;
  title: string;
  dateTimeLabel: string;
  locationLabel: string;
  attendeesCount: number;
  description?: string;
}

export interface Community {
  id: string;
  slug: string;
  name: string;
  description: string;
  category: CommunityCategory;
  coverImageUrl: string;
  locationLabel: string;
  province: string;
  memberCount: number;
  postsPerDay?: number;
  accessType: CommunityAccessType;
  membershipStatus: MembershipStatus;
  admins?: CommunityAdmin[];
  pinnedAnnouncement?: CommunityAnnouncement;
}

export interface CommunityDetailPayload {
  community: Community;
  posts: CommunityPost[];
  announcements: CommunityAnnouncement[];
  members: CommunityMember[];
  events: CommunityEvent[];
  rules: string[];
}

export interface CreateCommunityInput {
  name: string;
  description: string;
  category: CommunityCategory;
  province: string;
  locationLabel: string;
  accessType: CommunityAccessType;
}

export interface CommunitiesAdapter {
  readonly isMock: boolean;
  fetchCommunities: () => Promise<Community[]>;
  fetchCommunityBySlug: (slug: string) => Promise<CommunityDetailPayload | null>;
  fetchCommunityPosts: (slug: string) => Promise<CommunityPost[]>;
  fetchCommunityAnnouncements: (slug: string) => Promise<CommunityAnnouncement[]>;
  fetchCommunityMembers: (slug: string) => Promise<CommunityMember[]>;
  fetchCommunityEvents: (slug: string) => Promise<CommunityEvent[]>;
  createCommunity: (input: CreateCommunityInput) => Promise<Community>;
  updateMembership: (
    communityId: string,
    nextStatus: MembershipStatus,
  ) => Promise<Community>;
}

export const COMMUNITY_CATEGORY_LABELS: Record<CommunityCategory, string> = {
  civic: 'Civic & Roads',
  local: 'Local Communities',
  education: 'Education',
  technology: 'Technology',
  culture: 'Culture & Heritage',
  environment: 'Environment',
};

export const NEPAL_PROVINCES = [
  'Koshi Province',
  'Madhesh Province',
  'Bagmati Province',
  'Gandaki Province',
  'Lumbini Province',
  'Karnali Province',
  'Sudurpashchim Province',
] as const;
