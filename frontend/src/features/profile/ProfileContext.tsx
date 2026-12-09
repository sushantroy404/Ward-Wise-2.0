import { useCallback, useMemo, useState, type ReactNode } from 'react';
import { ProfileContext, type ProfileContextValue } from './profile-context';
import { profileMockAdapter } from './services/profileMockAdapter';
import type { ProfileAdapter, ProfileTab, UpdateProfileInput, UserProfile } from './types';

export interface ProfileProviderProps {
  children: ReactNode;
  adapter?: ProfileAdapter;
}

export function ProfileProvider({
  children,
  adapter = profileMockAdapter,
}: ProfileProviderProps) {
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<ProfileTab>('posts');

  const loadProfile = useCallback(
    async (profileId?: string) => {
      setIsLoading(true);
      setError(null);
      try {
        const loaded = await adapter.fetchProfile(profileId);
        setProfile(loaded);
        setActiveTab('posts');
      } catch (err) {
        setProfile(null);
        setError(err instanceof Error ? err.message : 'Unable to load profile.');
      } finally {
        setIsLoading(false);
      }
    },
    [adapter],
  );

  const toggleFollowProfile = useCallback(() => {
    setProfile((prev) => {
      if (!prev || prev.isOwnProfile) return prev;
      const nextFollowing = !prev.isFollowing;
      return {
        ...prev,
        isFollowing: nextFollowing,
        followerCount: nextFollowing
          ? prev.followerCount + 1
          : Math.max(0, prev.followerCount - 1),
      };
    });
  }, []);

  const updateProfile = useCallback((input: UpdateProfileInput) => {
    setProfile((prev) => {
      if (!prev || !prev.isOwnProfile) return prev;
      return {
        ...prev,
        name: input.name.trim() || prev.name,
        bio: input.bio.trim(),
        publicLocation: input.publicLocation?.trim() || undefined,
      };
    });
  }, []);

  const toggleLikePost = useCallback((postId: string) => {
    setProfile((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        posts: prev.posts.map((post) =>
          post.id === postId
            ? {
                ...post,
                isLiked: !post.isLiked,
                likeCount: post.isLiked ? Math.max(0, post.likeCount - 1) : post.likeCount + 1,
              }
            : post,
        ),
      };
    });
  }, []);

  const toggleSavePost = useCallback((postId: string) => {
    setProfile((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        posts: prev.posts.map((post) =>
          post.id === postId ? { ...post, isSaved: !post.isSaved } : post,
        ),
      };
    });
  }, []);

  const incrementSharePost = useCallback((postId: string) => {
    setProfile((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        posts: prev.posts.map((post) =>
          post.id === postId ? { ...post, shareCount: post.shareCount + 1 } : post,
        ),
      };
    });
  }, []);

  const addCommentToPost = useCallback((postId: string) => {
    setProfile((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        posts: prev.posts.map((post) =>
          post.id === postId ? { ...post, commentCount: post.commentCount + 1 } : post,
        ),
      };
    });
  }, []);

  const value = useMemo<ProfileContextValue>(
    () => ({
      profile,
      isLoading,
      error,
      activeTab,
      setActiveTab,
      loadProfile,
      toggleFollowProfile,
      updateProfile,
      toggleLikePost,
      toggleSavePost,
      incrementSharePost,
      addCommentToPost,
    }),
    [
      profile,
      isLoading,
      error,
      activeTab,
      loadProfile,
      toggleFollowProfile,
      updateProfile,
      toggleLikePost,
      toggleSavePost,
      incrementSharePost,
      addCommentToPost,
    ],
  );

  return <ProfileContext.Provider value={value}>{children}</ProfileContext.Provider>;
}
