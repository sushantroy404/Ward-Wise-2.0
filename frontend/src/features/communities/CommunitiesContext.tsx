import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react';
import {
  CommunitiesContext,
  type CategoryFilter,
  type CommunitiesContextValue,
  type ProvinceFilter,
} from './communities-context';
import { communitiesMockAdapter } from './services/communitiesMockAdapter';
import type {
  CommunitiesAdapter,
  Community,
  CommunityDetailPayload,
  CreateCommunityInput,
  MembershipStatus,
} from './types';

export interface CommunitiesProviderProps {
  children: ReactNode;
  adapter?: CommunitiesAdapter;
}

function getNextMembershipStatus(community: Community): MembershipStatus {
  if (community.membershipStatus === 'joined') {
    return 'not_joined';
  }
  if (community.membershipStatus === 'request_pending') {
    return 'not_joined';
  }
  return community.accessType === 'public' ? 'joined' : 'request_pending';
}

export function CommunitiesProvider({
  children,
  adapter = communitiesMockAdapter,
}: CommunitiesProviderProps) {
  const [communities, setCommunities] = useState<Community[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [selectedCategory, setSelectedCategory] = useState<CategoryFilter>('all');
  const [selectedProvince, setSelectedProvince] = useState<ProvinceFilter>('all');

  const [detail, setDetail] = useState<CommunityDetailPayload | null>(null);
  const [isDetailLoading, setIsDetailLoading] = useState<boolean>(false);
  const [detailError, setDetailError] = useState<string | null>(null);
  const [detailNotFound, setDetailNotFound] = useState<boolean>(false);

  const reload = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await adapter.fetchCommunities();
      setCommunities(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load communities.');
    } finally {
      setIsLoading(false);
    }
  }, [adapter]);

  useEffect(() => {
    void reload();
  }, [reload]);

  const loadCommunityBySlug = useCallback(
    async (slug: string) => {
      const normalized = slug.trim();
      if (!normalized) {
        setDetail(null);
        setDetailError(null);
        setDetailNotFound(true);
        setIsDetailLoading(false);
        return;
      }

      setIsDetailLoading(true);
      setDetailError(null);
      setDetailNotFound(false);
      try {
        const payload = await adapter.fetchCommunityBySlug(normalized);
        if (!payload) {
          setDetail(null);
          setDetailNotFound(true);
        } else {
          setDetail(payload);
        }
      } catch (err) {
        setDetail(null);
        setDetailError(
          err instanceof Error ? err.message : 'Unable to load community details.',
        );
      } finally {
        setIsDetailLoading(false);
      }
    },
    [adapter],
  );

  const provinces = useMemo(() => {
    const set = new Set<string>();
    communities.forEach((community) => {
      if (community.province) set.add(community.province);
    });
    return Array.from(set).sort();
  }, [communities]);

  const filteredCommunities = useMemo(() => {
    const query = searchQuery.trim().toLowerCase();
    return communities.filter((community) => {
      if (selectedCategory !== 'all' && community.category !== selectedCategory) {
        return false;
      }
      if (selectedProvince !== 'all' && community.province !== selectedProvince) {
        return false;
      }
      if (!query) return true;

      const haystack = [
        community.name,
        community.description,
        community.locationLabel,
        community.province,
        community.category,
      ]
        .join(' ')
        .toLowerCase();
      return haystack.includes(query);
    });
  }, [communities, searchQuery, selectedCategory, selectedProvince]);

  const hasActiveFilters =
    searchQuery.trim().length > 0 ||
    selectedCategory !== 'all' ||
    selectedProvince !== 'all';

  const clearFilters = useCallback(() => {
    setSearchQuery('');
    setSelectedCategory('all');
    setSelectedProvince('all');
  }, []);

  const toggleMembership = useCallback(
    async (community: Community) => {
      const nextStatus = getNextMembershipStatus(community);
      const updated = await adapter.updateMembership(community.id, nextStatus);
      setCommunities((prev) =>
        prev.map((item) => (item.id === updated.id ? updated : item)),
      );
      setDetail((prev) =>
        prev && prev.community.id === updated.id
          ? { ...prev, community: updated }
          : prev,
      );
    },
    [adapter],
  );

  const createCommunity = useCallback(
    async (input: CreateCommunityInput): Promise<Community> => {
      const created = await adapter.createCommunity(input);
      setCommunities((prev) => [created, ...prev]);
      return created;
    },
    [adapter],
  );

  const toggleDetailPostLike = useCallback((postId: string) => {
    setDetail((prev) => {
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

  const toggleDetailPostSave = useCallback((postId: string) => {
    setDetail((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        posts: prev.posts.map((post) =>
          post.id === postId ? { ...post, isSaved: !post.isSaved } : post,
        ),
      };
    });
  }, []);

  const incrementDetailPostShare = useCallback((postId: string) => {
    setDetail((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        posts: prev.posts.map((post) =>
          post.id === postId ? { ...post, shareCount: post.shareCount + 1 } : post,
        ),
      };
    });
  }, []);

  const addDetailPostComment = useCallback(
    (postId: string, authorName: string, text: string, authorAvatarUrl?: string) => {
      setDetail((prev) => {
        if (!prev) return prev;
        return {
          ...prev,
          posts: prev.posts.map((post) =>
            post.id === postId
              ? {
                  ...post,
                  commentCount: post.commentCount + 1,
                  comments: [
                    ...post.comments,
                    {
                      id: `comm-comment-${Date.now()}`,
                      authorName,
                      authorAvatarUrl,
                      createdAtLabel: 'Just now',
                      text,
                    },
                  ],
                }
              : post,
          ),
        };
      });
    },
    [],
  );

  const value = useMemo<CommunitiesContextValue>(
    () => ({
      communities,
      filteredCommunities,
      provinces,
      isLoading,
      error,
      searchQuery,
      selectedCategory,
      selectedProvince,
      hasActiveFilters,
      detail,
      isDetailLoading,
      detailError,
      detailNotFound,
      setSearchQuery,
      setSelectedCategory,
      setSelectedProvince,
      clearFilters,
      reload,
      loadCommunityBySlug,
      toggleMembership,
      createCommunity,
      toggleDetailPostLike,
      toggleDetailPostSave,
      incrementDetailPostShare,
      addDetailPostComment,
    }),
    [
      communities,
      filteredCommunities,
      provinces,
      isLoading,
      error,
      searchQuery,
      selectedCategory,
      selectedProvince,
      hasActiveFilters,
      detail,
      isDetailLoading,
      detailError,
      detailNotFound,
      clearFilters,
      reload,
      loadCommunityBySlug,
      toggleMembership,
      createCommunity,
      toggleDetailPostLike,
      toggleDetailPostSave,
      incrementDetailPostShare,
      addDetailPostComment,
    ],
  );

  return <CommunitiesContext.Provider value={value}>{children}</CommunitiesContext.Provider>;
}
