import { useContext, useState } from 'react';
import { Card } from '@/components/common';
import { CommunitiesContext } from './communities-context';
import { CommunitiesProvider } from './CommunitiesContext';
import { CommunitiesHeader } from './components/CommunitiesHeader';
import {
  CommunitiesEmptyState,
  CommunitiesErrorState,
  CommunitiesLoadingSkeleton,
} from './components/CommunitiesStates';
import { CommunityCard } from './components/CommunityCard';
import { CreateCommunityModal } from './components/CreateCommunityModal';
import { useCommunities } from './hooks/useCommunities';
import type { CommunitiesAdapter, Community, CreateCommunityInput } from './types';

export interface CommunitiesPageProps {
  adapter?: CommunitiesAdapter;
}

function CommunitiesDiscoveryContent() {
  const {
    communities,
    filteredCommunities,
    provinces,
    isLoading,
    error,
    searchQuery,
    selectedCategory,
    selectedProvince,
    hasActiveFilters,
    setSearchQuery,
    setSelectedCategory,
    setSelectedProvince,
    clearFilters,
    reload,
    toggleMembership,
    createCommunity,
  } = useCommunities();

  const [createModalOpen, setCreateModalOpen] = useState(false);
  const [updatingId, setUpdatingId] = useState<string | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const handleToggleMembership = async (community: Community) => {
    setUpdatingId(community.id);
    setActionError(null);
    try {
      await toggleMembership(community);
      if (community.membershipStatus === 'joined') {
        setStatusMessage(`Left ${community.name} (session preview).`);
      } else if (community.membershipStatus === 'request_pending') {
        setStatusMessage(`Cancelled join request for ${community.name}.`);
      } else if (community.accessType === 'public') {
        setStatusMessage(`Joined ${community.name} (session preview).`);
      } else {
        setStatusMessage(`Join request sent to ${community.name} (session preview).`);
      }
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Unable to update membership.');
    } finally {
      setUpdatingId(null);
    }
  };

  const handleCreateCommunity = async (input: CreateCommunityInput) => {
    setActionError(null);
    const created = await createCommunity(input);
    setStatusMessage(`Created "${created.name}" for this session.`);
  };

  return (
    <>
      <CommunitiesHeader
        searchQuery={searchQuery}
        selectedCategory={selectedCategory}
        selectedProvince={selectedProvince}
        provinces={provinces}
        totalCount={communities.length}
        filteredCount={filteredCommunities.length}
        hasActiveFilters={hasActiveFilters}
        onSearchChange={setSearchQuery}
        onCategoryChange={setSelectedCategory}
        onProvinceChange={setSelectedProvince}
        onClearFilters={clearFilters}
        onOpenCreateModal={() => setCreateModalOpen(true)}
      />

      {statusMessage ? (
        <Card
          variant="subtle"
          padding="sm"
          role="status"
          className="flex items-center justify-between gap-sm px-md"
        >
          <span className="font-body text-body-sm text-light-on-surface dark:text-dark-on-surface">
            {statusMessage}
          </span>
          <button
            type="button"
            onClick={() => setStatusMessage(null)}
            className="font-label text-label-md text-light-primary dark:text-dark-primary hover:underline"
          >
            Dismiss
          </button>
        </Card>
      ) : null}

      {actionError ? (
        <Card
          variant="subtle"
          padding="sm"
          role="alert"
          className="flex items-center justify-between gap-sm px-md border-alert/40"
        >
          <span className="font-body text-body-sm text-alert">{actionError}</span>
          <button
            type="button"
            onClick={() => setActionError(null)}
            className="font-label text-label-md text-alert hover:underline"
          >
            Dismiss
          </button>
        </Card>
      ) : null}

      {isLoading ? (
        <CommunitiesLoadingSkeleton />
      ) : error ? (
        <CommunitiesErrorState message={error} onRetry={() => void reload()} />
      ) : filteredCommunities.length === 0 ? (
        <CommunitiesEmptyState
          hasFilters={hasActiveFilters}
          onClearFilters={clearFilters}
          onCreateCommunity={() => setCreateModalOpen(true)}
        />
      ) : (
        <section
          aria-label="Communities list"
          className="grid grid-cols-1 md:grid-cols-2 gap-md"
        >
          {filteredCommunities.map((community) => (
            <CommunityCard
              key={community.id}
              community={community}
              isUpdating={updatingId === community.id}
              onToggleMembership={(target) => void handleToggleMembership(target)}
            />
          ))}
        </section>
      )}

      <CreateCommunityModal
        isOpen={createModalOpen}
        onClose={() => setCreateModalOpen(false)}
        onCreate={handleCreateCommunity}
      />
    </>
  );
}

export function CommunitiesPage({ adapter }: CommunitiesPageProps) {
  const existingContext = useContext(CommunitiesContext);

  if (existingContext) {
    return <CommunitiesDiscoveryContent />;
  }

  return (
    <CommunitiesProvider adapter={adapter}>
      <CommunitiesDiscoveryContent />
    </CommunitiesProvider>
  );
}
