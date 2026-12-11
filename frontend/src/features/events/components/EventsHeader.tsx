import { Button, Card, IconButton, Input } from '@/components/common';
import { cn } from '@/lib/cn';
import type { EventCategoryFilter } from '../events-context';
import { EVENT_CATEGORY_LABELS, type EventCategory } from '../types';

export interface EventsHeaderProps {
  searchQuery: string;
  selectedCategory: EventCategoryFilter;
  selectedProvince: string;
  provinces: string[];
  totalCount: number;
  filteredCount: number;
  hasActiveFilters: boolean;
  onSearchChange: (value: string) => void;
  onCategoryChange: (category: EventCategoryFilter) => void;
  onProvinceChange: (province: string) => void;
  onClearFilters: () => void;
  onOpenHostModal: () => void;
}

const CATEGORY_OPTIONS: Array<{ id: EventCategoryFilter; label: string }> = [
  { id: 'all', label: 'All Events' },
  ...(Object.entries(EVENT_CATEGORY_LABELS) as Array<[EventCategory, string]>).map(
    ([id, label]) => ({ id, label }),
  ),
];

export function EventsHeader({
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
  onOpenHostModal,
}: EventsHeaderProps) {
  return (
    <Card as="section" variant="default" padding="lg" className="flex flex-col gap-md">
      <div className="flex flex-wrap items-start justify-between gap-md">
        <div className="min-w-0">
          <h1 className="font-title text-title-lg text-light-on-surface dark:text-dark-on-surface">
            Local &amp; Community Events
          </h1>
          <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant mt-xs">
            Upcoming civic meetups, cleanups, cultural fairs, and campus gatherings across Nepal.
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
          onClick={onOpenHostModal}
        >
          Host Event
        </Button>
      </div>

      {/* Search + Province Filter */}
      <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-sm">
        <Input
          type="search"
          label="Search events"
          hideLabel
          leftIcon="search"
          shape="pill"
          inputSize="md"
          value={searchQuery}
          onChange={(event) => onSearchChange(event.target.value)}
          placeholder="Search events, venues, organizers, or cities..."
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
          <label htmlFor="events-province-filter" className="sr-only">
            Filter by province
          </label>
          <select
            id="events-province-filter"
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
        aria-label="Event categories"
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

      {/* Results summary */}
      <div className="flex items-center justify-between gap-sm pt-xs border-t border-light-outline/70 dark:border-dark-outline/70">
        <span className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
          Showing <strong className="text-light-on-surface dark:text-dark-on-surface">{filteredCount}</strong>{' '}
          of {totalCount} events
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
