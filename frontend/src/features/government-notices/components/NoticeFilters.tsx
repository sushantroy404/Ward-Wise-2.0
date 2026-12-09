import React from 'react';
import { NoticeFilterState, NoticePriority } from '../types';

interface NoticeFiltersProps {
  filters: NoticeFilterState;
  onFilterChange: (newFilters: Partial<NoticeFilterState>) => void;
  onResetFilters: () => void;
  authorities: string[];
  wards: number[];
  activeFilterCount: number;
}

export const NoticeFilters: React.FC<NoticeFiltersProps> = ({
  filters,
  onFilterChange,
  onResetFilters,
  authorities,
  wards,
  activeFilterCount,
}) => {
  return (
    <div className="bg-light-surface-container rounded-lg border border-light-outline p-4 space-y-4">
      <div className="flex items-center justify-between pb-2 border-b border-light-outline">
        <div className="flex items-center gap-2">
          <svg
            className="w-4 h-4 text-light-primary"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
            aria-hidden="true"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeWidth="2"
              d="M3 4a1 1 0 011-1h16a1 1 0 011 1v2.586a1 1 0 01-.293.707l-6.414 6.414a1 1 0 00-.293.707V17l-4 4v-6.586a1 1 0 00-.293-.707L3.293 7.293A1 1 0 013 6.586V4z"
            />
          </svg>
          <span className="text-title-md font-body font-semibold text-light-on-surface">
            Filter Notices
          </span>
          {activeFilterCount > 0 && (
            <span className="text-label-xs bg-light-primary text-light-on-primary px-1.5 py-0.5 rounded-full font-semibold">
              {activeFilterCount}
            </span>
          )}
        </div>

        {activeFilterCount > 0 && (
          <button
            type="button"
            onClick={onResetFilters}
            className="text-label-xs font-semibold text-crimson-red hover:underline transition-colors"
          >
            Reset all
          </button>
        )}
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        {/* Priority Filter */}
        <div>
          <label
            htmlFor="filter-priority"
            className="block text-label-xs font-semibold uppercase tracking-wider text-light-on-surface-variant mb-1"
          >
            Priority
          </label>
          <select
            id="filter-priority"
            value={filters.priority}
            onChange={(e) =>
              onFilterChange({
                priority: e.target.value as 'all' | NoticePriority,
              })
            }
            className="w-full px-3 py-1.5 rounded border border-light-outline bg-light-surface text-light-on-surface text-body-sm focus:outline-none focus:ring-1 focus:ring-light-primary"
          >
            <option value="all">All Priorities</option>
            <option value="urgent">Urgent Only</option>
            <option value="important">Important Only</option>
            <option value="normal">Normal Priority</option>
          </select>
        </div>

        {/* Issuing Authority Filter */}
        <div>
          <label
            htmlFor="filter-authority"
            className="block text-label-xs font-semibold uppercase tracking-wider text-light-on-surface-variant mb-1"
          >
            Issuing Authority
          </label>
          <select
            id="filter-authority"
            value={filters.issuingAuthority}
            onChange={(e) => onFilterChange({ issuingAuthority: e.target.value })}
            className="w-full px-3 py-1.5 rounded border border-light-outline bg-light-surface text-light-on-surface text-body-sm focus:outline-none focus:ring-1 focus:ring-light-primary"
          >
            <option value="all">All Authorities</option>
            {authorities.map((auth) => (
              <option key={auth} value={auth}>
                {auth}
              </option>
            ))}
          </select>
        </div>

        {/* Ward Filter */}
        <div>
          <label
            htmlFor="filter-ward"
            className="block text-label-xs font-semibold uppercase tracking-wider text-light-on-surface-variant mb-1"
          >
            Ward Jurisdiction
          </label>
          <select
            id="filter-ward"
            value={filters.ward}
            onChange={(e) => onFilterChange({ ward: e.target.value })}
            className="w-full px-3 py-1.5 rounded border border-light-outline bg-light-surface text-light-on-surface text-body-sm focus:outline-none focus:ring-1 focus:ring-light-primary"
          >
            <option value="all">All Wards / National</option>
            {wards.map((ward) => (
              <option key={ward} value={ward.toString()}>
                Ward {ward}
              </option>
            ))}
          </select>
        </div>

        {/* Sort By */}
        <div>
          <label
            htmlFor="filter-sort"
            className="block text-label-xs font-semibold uppercase tracking-wider text-light-on-surface-variant mb-1"
          >
            Sort Order
          </label>
          <select
            id="filter-sort"
            value={filters.sortBy}
            onChange={(e) =>
              onFilterChange({
                sortBy: e.target.value as 'latest' | 'oldest' | 'priority',
              })
            }
            className="w-full px-3 py-1.5 rounded border border-light-outline bg-light-surface text-light-on-surface text-body-sm focus:outline-none focus:ring-1 focus:ring-light-primary"
          >
            <option value="latest">Latest Published</option>
            <option value="priority">Highest Priority First</option>
            <option value="oldest">Oldest First</option>
          </select>
        </div>
      </div>
    </div>
  );
};
