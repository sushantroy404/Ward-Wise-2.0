import { createContext } from 'react';
import type { ProfileTab, UpdateProfileInput, UserProfile } from './types';

export interface ProfileContextValue {
  profile: UserProfile | null;
  isLoading: boolean;
  error: string | null;
  activeTab: ProfileTab;
  setActiveTab: (tab: ProfileTab) => void;
  loadProfile: (profileId?: string) => Promise<void>;
  toggleFollowProfile: () => void;
  updateProfile: (input: UpdateProfileInput) => void;
  toggleLikePost: (postId: string) => void;
  toggleSavePost: (postId: string) => void;
  incrementSharePost: (postId: string) => void;
  addCommentToPost: (postId: string) => void;
}

export const ProfileContext = createContext<ProfileContextValue | undefined>(undefined);
