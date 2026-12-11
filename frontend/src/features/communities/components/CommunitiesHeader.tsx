import { Button, Card, Input } from '@/components/common';
import { cn } from '@/lib/cn';
import type { CategoryFilter } from '../communities-context';
import { COMMUNITY_CATEGORY_LABELS, type CommunityCategory } from '../types';

export interface CommunitiesHeaderProps {
  searchQuery: string;
  selectedCategory: CategoryFilter;
  selectedProvince: string;
  provinces: string[];
  totalCount: number;
  filteredCount: number;
  hasActiveFilters: boolean;
  onSearchChange: (value: string) => void;
  onCategoryChange: (category: CategoryFilter) => void;
  onProvinceChange: (province: string) => void;
  onClearFilters: () => void;
  onOpenCreateModal: () => void;
}

const CATEGORY_OPTIONS: Array<{ id: CategoryFilter; label: string }> = [
  { id: 'all', label: 'All' },
  ...(Object.entries(COMMUNITY_CATEGORY_LABELS) as Array<[CommunityCategory, string]>).map(
    ([id, label]) => ({ id, label }),
  ),
];

export function CommunitiesHeader({
  searchQuery,
  selectedCategory,
  selectedProvince,
  provinces,
  totalCount,
  filteredCount,
  hasActiveFilters,
  onSearchChange,
  onCategoryChange,
  onProvinceChange,
  onClearFilters,
  onOpenCreateModal,
}: CommunitiesHeaderProps) {
  return (
    <Card as="section" variant="default" padding="lg" className="flex flex-col gap-md">
      <div className="flex flex-wrap items-start justify-between gap-md">
        <div className="min-w-0">
          <h1 className="font-title text-title-lg text-light-on-surface dark:text-dark-on-surface">
            Discover Communities
          </h1>
          <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant mt-xs">
            Public, private, and restricted local groups across Nepal by province, municipality,
            and interest.
          </p>
        </div>

        <Button
          type="button"
          variant="primary"
          size="md"
          leftIcon={
            <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
              add
            </span>
          }
          onClick={onOpenCreateModal}
        >
          Create Community
        </Button>
      </div>

      {/* Search + Province Filter */}
      <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-sm">
        <Input
          type="search"
          label="Search communities"
          hideLabel
          leftIcon="search"
          shape="pill"
          inputSize="md"
          value={searchQuery}
          onChange={(event) => onSearchChange(event.target.value)}
          placeholder="Search communities, districts, or topics..."
          containerClassName="flex-1"
        />

        <div className="flex items-center gap-xs shrink-0">
          <label htmlFor="communities-province-filter" className="sr-only">
            Filter by province
          </label>
          <select
            id="communities-province-filter"
            aria-label="Filter by province"
            value={selectedProvince}
            onChange={(event) => onProvinceChange(event.target.value)}
            className="h-9 rounded-full bg-light-surface-hover dark:bg-dark-surface-hover border border-light-outline dark:border-dark-outline px-md font-label text-label-md text-light-on-surface dark:text-dark-on-surface focus:outline-none focus:ring-2 focus:ring-light-primary dark:focus:ring-dark-primary transition-colors duration-state-change"
          >
            <option value="all">All Provinces</option>
            {provinces.map((province) => (
              <option key={province} value={province}>
                {province}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Category Pills */}
      <div
        role="group"
        aria-label="Community categories"
        className="flex flex-wrap items-center gap-xs"
      >
        {CATEGORY_OPTIONS.map((option) => {
          const isActive = selectedCategory === option.id;
          return (
            <button
              key={option.id}
              type="button"
              aria-pressed={isActive}
              onClick={() => onCategoryChange(option.id)}
              className={cn(
                'px-md py-xs rounded-full font-label text-label-md transition-colors duration-state-change focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-primary dark:focus-visible:ring-dark-primary',
                isActive
                  ? 'bg-light-primary text-light-on-primary dark:bg-dark-primary dark:text-dark-on-primary'
                  : 'bg-light-surface-hover dark:bg-dark-surface-hover border border-light-outline dark:border-dark-outline text-light-on-surface dark:text-dark-on-surface hover:bg-light-outline dark:hover:bg-dark-outline',
              )}
            >
              {option.label}
            </button>
          );
        })}
      </div>

      {/* Results count & reset */}
      <div className="flex items-center justify-between gap-sm pt-xs border-t border-light-outline/70 dark:border-dark-outline/70">
        <span className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
          Showing <strong className="text-light-on-surface dark:text-dark-on-surface">{filteredCount}</strong>{' '}
          of {totalCount} communities
        </span>

        {hasActiveFilters ? (
          <button
            type="button"
            onClick={onClearFilters}
            className="font-label text-label-md text-light-primary dark:text-dark-primary hover:underline"
          >
            Clear filters
          </button>
        ) : null}
      </div>
    </Card>
  );
}
