import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react';
import type { Community, CommunityCategory } from '@/features/communities';
import { ExploreContext, type ExploreContextValue } from './explore-context';
import { exploreMockAdapter } from './services/exploreMockAdapter';
import type {
  ExploreAdapter,
  ExploreCategory,
  ExplorePerson,
  ExplorePost,
  TrendingDiscussion,
} from './types';

export interface ExploreProviderProps {
  children: ReactNode;
  adapter?: ExploreAdapter;
}

const COMMUNITY_TO_EXPLORE_CATEGORY: Record<CommunityCategory, Exclude<ExploreCategory, 'all'>> = {
  civic: 'civic-roads',
  local: 'local-economy',
  technology: 'local-economy',
  education: 'education',
  culture: 'heritage-culture',
  environment: 'environment',
};

export function ExploreProvider({
  children,
  adapter = exploreMockAdapter,
}: ExploreProviderProps) {
  const [trending, setTrending] = useState<TrendingDiscussion[]>([]);
  const [posts, setPosts] = useState<ExplorePost[]>([]);
  const [communities, setCommunities] = useState<Community[]>([]);
  const [people, setPeople] = useState<ExplorePerson[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [selectedCategory, setSelectedCategory] = useState<ExploreCategory>('all');
  const [selectedProvince, setSelectedProvince] = useState<string>('all');

  const reload = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const payload = await adapter.fetchExplore();
      setTrending(payload.trending);
      setPosts(payload.posts);
      setCommunities(payload.communities);
      setPeople(payload.people);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load Explore.');
    } finally {
      setIsLoading(false);
    }
  }, [adapter]);

  useEffect(() => {
    void reload();
  }, [reload]);

  const provinces = useMemo(() => {
    const set = new Set<string>();
    communities.forEach((c) => {
      if (c.province) set.add(c.province);
    });
    posts.forEach((p) => {
      if (p.province) set.add(p.province);
    });
    return Array.from(set).sort();
  }, [communities, posts]);

  const normalizedQuery = searchQuery.trim().toLowerCase();

  const filteredTrending = useMemo(() => {
    return trending.filter((item) => {
      if (selectedCategory !== 'all' && item.category !== selectedCategory) return false;
      if (selectedProvince !== 'all' && item.province !== selectedProvince) return false;
      if (!normalizedQuery) return true;
      return [item.topicLabel, item.title, item.meta, item.province]
        .join(' ')
        .toLowerCase()
        .includes(normalizedQuery);
    });
  }, [trending, selectedCategory, selectedProvince, normalizedQuery]);

  const filteredPosts = useMemo(() => {
    return posts.filter((post) => {
      if (selectedCategory !== 'all' && post.category !== selectedCategory) return false;
      if (selectedProvince !== 'all' && post.province !== selectedProvince) return false;
      if (!normalizedQuery) return true;
      return [
        post.content,
        post.author.name,
        post.community?.name,
        post.locationLabel,
        post.province,
      ]
        .filter(Boolean)
        .join(' ')
        .toLowerCase()
        .includes(normalizedQuery);
    });
  }, [posts, selectedCategory, selectedProvince, normalizedQuery]);

  const filteredCommunities = useMemo(() => {
    return communities.filter((community) => {
      if (
        selectedCategory !== 'all' &&
        COMMUNITY_TO_EXPLORE_CATEGORY[community.category] !== selectedCategory
      ) {
        return false;
      }
      if (selectedProvince !== 'all' && community.province !== selectedProvince) return false;
      if (!normalizedQuery) return true;
      return [
        community.name,
        community.description,
        community.locationLabel,
        community.province,
        community.category,
      ]
        .join(' ')
        .toLowerCase()
        .includes(normalizedQuery);
    });
  }, [communities, selectedCategory, selectedProvince, normalizedQuery]);

  const filteredPeople = useMemo(() => {
    return people.filter((person) => {
      if (selectedCategory !== 'all' && person.category !== selectedCategory) return false;
      if (selectedProvince !== 'all' && person.province !== selectedProvince) return false;
      if (!normalizedQuery) return true;
      return [person.name, person.roleLabel, person.locationLabel, person.province]
        .join(' ')
        .toLowerCase()
        .includes(normalizedQuery);
    });
  }, [people, selectedCategory, selectedProvince, normalizedQuery]);

  const hasActiveFilters =
    normalizedQuery.length > 0 ||
    selectedCategory !== 'all' ||
    selectedProvince !== 'all';

  const hasAnyResults =
    filteredTrending.length > 0 ||
    filteredPosts.length > 0 ||
    filteredCommunities.length > 0 ||
    filteredPeople.length > 0;

  const clearFilters = useCallback(() => {
    setSearchQuery('');
    setSelectedCategory('all');
    setSelectedProvince('all');
  }, []);

  const toggleCommunityMembership = useCallback(
    async (community: Community) => {
      const updated = await adapter.toggleCommunityMembership(community);
      setCommunities((prev) =>
        prev.map((item) => (item.id === updated.id ? updated : item)),
      );
    },
    [adapter],
  );

  const toggleFollowPerson = useCallback((personId: string) => {
    setPeople((prev) =>
      prev.map((person) =>
        person.id === personId ? { ...person, isFollowing: !person.isFollowing } : person,
      ),
    );
  }, []);

  const toggleLikePost = useCallback((postId: string) => {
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

  const toggleSavePost = useCallback((postId: string) => {
    setPosts((prev) =>
      prev.map((post) => (post.id === postId ? { ...post, isSaved: !post.isSaved } : post)),
    );
  }, []);

  const incrementSharePost = useCallback((postId: string) => {
    setPosts((prev) =>
      prev.map((post) =>
        post.id === postId ? { ...post, shareCount: post.shareCount + 1 } : post,
      ),
    );
  }, []);

  const addCommentToPost = useCallback(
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
                    id: `exp-comment-${Date.now()}`,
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

  const value = useMemo<ExploreContextValue>(
    () => ({
      trending,
      posts,
      communities,
      people,
      filteredTrending,
      filteredPosts,
      filteredCommunities,
      filteredPeople,
      provinces,
      isLoading,
      error,
      searchQuery,
      selectedCategory,
      selectedProvince,
      hasActiveFilters,
      hasAnyResults,
      setSearchQuery,
      setSelectedCategory,
      setSelectedProvince,
      clearFilters,
      reload,
      toggleCommunityMembership,
      toggleFollowPerson,
      toggleLikePost,
      toggleSavePost,
      incrementSharePost,
      addCommentToPost,
    }),
    [
      trending,
      posts,
      communities,
      people,
      filteredTrending,
      filteredPosts,
      filteredCommunities,
      filteredPeople,
      provinces,
      isLoading,
      error,
      searchQuery,
      selectedCategory,
      selectedProvince,
      hasActiveFilters,
      hasAnyResults,
      clearFilters,
      reload,
      toggleCommunityMembership,
      toggleFollowPerson,
      toggleLikePost,
      toggleSavePost,
      incrementSharePost,
      addCommentToPost,
    ],
  );

  return <ExploreContext.Provider value={value}>{children}</ExploreContext.Provider>;
}
