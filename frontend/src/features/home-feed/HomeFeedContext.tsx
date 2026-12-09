import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react';
import { HomeFeedContext, type HomeFeedContextValue } from './home-feed-context';
import { homeFeedMockAdapter } from './services/homeFeedMockAdapter';
import type {
  CreatePostInput,
  FeedPost,
  FeedTab,
  HomeFeedAdapter,
  SuggestedCommunityItem,
  SuggestedPersonItem,
  UpcomingEventItem,
} from './types';

export interface HomeFeedProviderProps {
  children: ReactNode;
  adapter?: HomeFeedAdapter;
  defaultTab?: FeedTab;
}

export function HomeFeedProvider({
  children,
  adapter = homeFeedMockAdapter,
  defaultTab = 'for-you',
}: HomeFeedProviderProps) {
  const [posts, setPosts] = useState<FeedPost[]>([]);
  const [upcomingEvents, setUpcomingEvents] = useState<UpcomingEventItem[]>([]);
  const [suggestedCommunities, setSuggestedCommunities] = useState<SuggestedCommunityItem[]>([]);
  const [suggestedPeople, setSuggestedPeople] = useState<SuggestedPersonItem[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<FeedTab>(defaultTab);
  const [searchQuery, setSearchQuery] = useState('');

  const loadFeed = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const payload = await adapter.fetchFeed();
      setPosts(payload.posts);
      setUpcomingEvents(payload.upcomingEvents);
      setSuggestedCommunities(payload.suggestedCommunities);
      setSuggestedPeople(payload.suggestedPeople);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load community feed.');
    } finally {
      setIsLoading(false);
    }
  }, [adapter]);

  useEffect(() => {
    void loadFeed();
  }, [loadFeed]);

  const createPost = useCallback(
    (input: CreatePostInput, authorName: string, authorAvatarUrl?: string) => {
      const newPost = adapter.createPost(input, authorName, authorAvatarUrl);
      setPosts((prev) => [newPost, ...prev]);
    },
    [adapter],
  );

  const toggleLike = useCallback((postId: string) => {
    setPosts((prev) =>
      prev.map((post) =>
        post.id === postId
          ? {
              ...post,
              isLiked: !post.isLiked,
              likeCount: post.isLiked ? Math.max(0, post.likeCount - 1) : post.likeCount + 1,
            }
          : post,
      ),
    );
  }, []);

  const toggleSave = useCallback((postId: string) => {
    setPosts((prev) =>
      prev.map((post) => (post.id === postId ? { ...post, isSaved: !post.isSaved } : post)),
    );
  }, []);

  const incrementShare = useCallback((postId: string) => {
    setPosts((prev) =>
      prev.map((post) =>
        post.id === postId ? { ...post, shareCount: post.shareCount + 1 } : post,
      ),
    );
  }, []);

  const addComment = useCallback(
    (postId: string, authorName: string, text: string, authorAvatarUrl?: string) => {
      setPosts((prev) =>
        prev.map((post) =>
          post.id === postId
            ? {
                ...post,
                commentCount: post.commentCount + 1,
                comments: [
                  ...post.comments,
                  {
                    id: `comment-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`,
                    authorName,
                    authorAvatarUrl,
                    createdAtLabel: 'Just now',
                    text,
                  },
                ],
              }
            : post,
        ),
      );
    },
    [],
  );

  const toggleJoinCommunity = useCallback((communityId: string) => {
    setSuggestedCommunities((prev) =>
      prev.map((item) =>
        item.id === communityId ? { ...item, isJoined: !item.isJoined } : item,
      ),
    );
  }, []);

  const toggleFollowPerson = useCallback((personId: string) => {
    setSuggestedPeople((prev) =>
      prev.map((person) =>
        person.id === personId ? { ...person, isFollowing: !person.isFollowing } : person,
      ),
    );
  }, []);

  const dismissPerson = useCallback((personId: string) => {
    setSuggestedPeople((prev) => prev.filter((person) => person.id !== personId));
  }, []);

  const value = useMemo<HomeFeedContextValue>(
    () => ({
      posts,
      upcomingEvents,
      suggestedCommunities,
      suggestedPeople,
      isLoading,
      error,
      activeTab,
      searchQuery,
      setActiveTab,
      setSearchQuery,
      reload: loadFeed,
      createPost,
      toggleLike,
      toggleSave,
      incrementShare,
      addComment,
      toggleJoinCommunity,
      toggleFollowPerson,
      dismissPerson,
    }),
    [
      posts,
      upcomingEvents,
      suggestedCommunities,
      suggestedPeople,
      isLoading,
      error,
      activeTab,
      searchQuery,
      loadFeed,
      createPost,
      toggleLike,
      toggleSave,
      incrementShare,
      addComment,
      toggleJoinCommunity,
      toggleFollowPerson,
      dismissPerson,
    ],
  );

  return <HomeFeedContext.Provider value={value}>{children}</HomeFeedContext.Provider>;
}
