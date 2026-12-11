import { Card, IconButton, Input } from '@/components/common';
import { cn } from '@/lib/cn';
import { EXPLORE_CATEGORY_LABELS, type ExploreCategory } from '../types';

export interface ExploreHeaderProps {
  searchQuery: string;
  selectedCategory: ExploreCategory;
  selectedProvince: string;
  provinces: string[];
  hasActiveFilters: boolean;
  onSearchChange: (value: string) => void;
  onCategoryChange: (category: ExploreCategory) => void;
  onProvinceChange: (province: string) => void;
  onClearFilters: () => void;
}

const CATEGORIES = Object.entries(EXPLORE_CATEGORY_LABELS) as Array<[ExploreCategory, string]>;

export function ExploreHeader({
  searchQuery,
  selectedCategory,
  selectedProvince,
  provinces,
  hasActiveFilters,
  onSearchChange,
  onCategoryChange,
  onProvinceChange,
  onClearFilters,
}: ExploreHeaderProps) {
  return (
    <Card as="section" variant="default" padding="lg" className="flex flex-col gap-md">
      <div className="flex flex-wrap items-start justify-between gap-md">
        <div className="min-w-0">
          <h1 className="font-title text-title-lg text-light-on-surface dark:text-dark-on-surface">
            Explore Nepal
          </h1>
          <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant mt-xs">
            Discover trending civic discussions, local communities, and public updates across Nepal.
          </p>
        </div>

        {hasActiveFilters ? (
          <button
            type="button"
            onClick={onClearFilters}
            className="font-label text-label-md text-light-primary dark:text-dark-primary hover:underline shrink-0"
          >
            Clear all filters
          </button>
        ) : null}
      </div>

      {/* Search + Province Filter */}
      <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-sm">
        <Input
          type="search"
          label="Search Explore"
          hideLabel
          leftIcon="search"
          shape="pill"
          inputSize="md"
          value={searchQuery}
          onChange={(event) => onSearchChange(event.target.value)}
          placeholder="Search topics, districts, wards..."
          containerClassName="flex-1"
          rightElement={
            searchQuery ? (
              <IconButton
                icon="close"
                variant="ghost"
                size="sm"
                aria-label="Clear search"
                onClick={() => onSearchChange('')}
              />
            ) : undefined
          }
        />

        <div className="shrink-0">
          <label htmlFor="explore-province-filter" className="sr-only">
            Filter by province
          </label>
          <select
            id="explore-province-filter"
            aria-label="Filter by province"
            value={selectedProvince}
            onChange={(event) => onProvinceChange(event.target.value)}
            className="w-full sm:w-auto h-9 rounded-full bg-light-surface-hover dark:bg-dark-surface-hover border border-light-outline dark:border-dark-outline px-md font-label text-label-md text-light-on-surface dark:text-dark-on-surface focus:outline-none focus:ring-2 focus:ring-light-primary dark:focus:ring-dark-primary transition-colors duration-state-change"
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
        aria-label="Explore categories"
        className="flex flex-wrap items-center gap-xs pt-xs"
      >
        {CATEGORIES.map(([id, label]) => {
          const isActive = selectedCategory === id;
          return (
            <button
              key={id}
              type="button"
              aria-pressed={isActive}
              onClick={() => onCategoryChange(id)}
              className={cn(
                'px-md py-xs rounded-full font-label text-label-md transition-colors duration-state-change focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-primary dark:focus-visible:ring-dark-primary',
                isActive
                  ? 'bg-light-primary text-light-on-primary dark:bg-dark-primary dark:text-dark-on-primary'
                  : 'bg-light-surface-hover dark:bg-dark-surface-hover border border-light-outline dark:border-dark-outline text-light-on-surface dark:text-dark-on-surface hover:bg-light-outline dark:hover:bg-dark-outline',
              )}
            >
              {label}
            </button>
          );
        })}
      </div>
    </Card>
  );
}
