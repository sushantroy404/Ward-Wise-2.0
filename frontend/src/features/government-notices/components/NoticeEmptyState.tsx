import React from 'react';

interface NoticeEmptyStateProps {
  hasFilters: boolean;
  onClearFilters: () => void;
}

export const NoticeEmptyState: React.FC<NoticeEmptyStateProps> = ({
  hasFilters,
  onClearFilters,
}) => {
  return (
    <div className="bg-light-surface-container rounded-lg border border-dashed border-light-outline p-8 text-center space-y-4">
      <div className="w-12 h-12 mx-auto rounded-full bg-light-primary-container text-light-primary flex items-center justify-center">
        <svg
          className="w-6 h-6"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
          aria-hidden="true"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth="1.5"
            d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
          />
        </svg>
      </div>

      <div className="max-w-md mx-auto space-y-1">
        <h3 className="text-title-md font-body font-semibold text-light-on-surface">
          No matching government notices found
        </h3>
        <p className="text-body-sm text-light-on-surface-variant">
          {hasFilters
            ? 'We could not find any official notices matching your search keywords or filter criteria.'
            : 'There are currently no notices published in this section.'}
        </p>
      </div>

      {hasFilters && (
        <div>
          <button
            type="button"
            onClick={onClearFilters}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded text-label-md font-semibold bg-light-primary text-light-on-primary hover:bg-light-primary-hover transition-colors shadow-sm"
          >
            <svg
              className="w-4 h-4"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
              aria-hidden="true"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth="2"
                d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
              />
            </svg>
            Clear Search & Filters
          </button>
        </div>
      )}
    </div>
  );
};
