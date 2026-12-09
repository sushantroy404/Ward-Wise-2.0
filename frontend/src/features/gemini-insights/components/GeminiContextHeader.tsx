import React from 'react';

export interface GeminiContextHeaderProps {
  title?: string;
  subtitle?: string;
  statusBadgeText?: string;
  onBack?: () => void;
}

export const GeminiContextHeader: React.FC<GeminiContextHeaderProps> = ({
  title = 'Gemini Insights',
  subtitle = 'Contextual analysis for selected community post',
  statusBadgeText = 'Post & Photo Analyzed',
  onBack,
}) => {
  return (
    <div className="bg-light-surface-container border border-light-outline rounded shadow-sm px-lg py-sm flex items-center justify-between gap-md">
      <div className="flex items-center gap-sm min-w-0">
        <button
          type="button"
          onClick={onBack}
          aria-label="Back to feed"
          className="w-8 h-8 rounded-full bg-light-surface-hover hover:bg-light-outline text-light-on-surface flex items-center justify-center shrink-0 transition-colors duration-state-change focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-primary"
        >
          <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
            arrow_back
          </span>
        </button>
        <div className="min-w-0">
          <h1 className="font-title text-title-lg text-light-on-surface truncate">
            {title}
          </h1>
          <p className="font-body text-body-sm text-light-on-surface-variant truncate">
            {subtitle}
          </p>
        </div>
      </div>
      <span className="shrink-0 px-sm py-xs rounded-full bg-light-primary-container text-light-on-primary-container font-label text-label-xs">
        {statusBadgeText}
      </span>
    </div>
  );
};
