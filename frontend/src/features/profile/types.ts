import type { PostData } from '@/types/common';

export type ProfileTab = 'posts' | 'about' | 'communities' | 'followers' | 'saved';

export interface ProfileCommunity {
  id: string;
  name: string;
  roleLabel?: string;
  memberCountLabel?: string;
  avatarUrl?: string;
  to: string;
}

export interface ProfileFollower {
  id: string;
  name: string;
  subtitle?: string;
  avatarUrl?: string;
  profileTo: string;
}

export interface UserProfile {
  id: string;
  name: string;
  avatarUrl?: string;
  coverUrl?: string;
  publicLocation?: string;
  bio: string;
  joinedLabel: string;
  roleTag?: string;
  followerCount: number;
  followingCount: number;
  isOwnProfile: boolean;
  isFollowing: boolean;
  posts: PostData[];
  communities: ProfileCommunity[];
  followers: ProfileFollower[];
  savedPreviewPosts: PostData[];
}

export interface UpdateProfileInput {
  name: string;
  bio: string;
  publicLocation?: string;
}

export interface ProfileAdapter {
  readonly isMock: boolean;
  fetchProfile: (profileId?: string) => Promise<UserProfile>;
}
