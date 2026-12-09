import React from 'react';

interface NoticeNotFoundProps {
  noticeId?: string;
  onNavigateBack?: () => void;
}

export const NoticeNotFound: React.FC<NoticeNotFoundProps> = ({
  noticeId,
  onNavigateBack,
}) => {
  return (
    <div className="bg-light-surface-container rounded-lg border border-dashed border-light-outline p-8 sm:p-12 text-center space-y-4">
      <div className="w-14 h-14 mx-auto rounded-full bg-light-surface border border-light-outline text-light-on-surface-variant flex items-center justify-center">
        <svg
          className="w-7 h-7 text-light-on-surface-variant/70"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
          aria-hidden="true"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth="1.5"
            d="M9.172 16.172a4 4 0 015.656 0M9 10h.01M15 10h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
          />
        </svg>
      </div>

      <div className="max-w-md mx-auto space-y-2">
        <h2 className="text-title-lg font-display font-bold text-light-on-surface">
          Notice Not Found
        </h2>
        <p className="text-body-md text-light-on-surface-variant leading-relaxed">
          {noticeId ? (
            <>
              The requested public notice with identifier{' '}
              <code className="px-1.5 py-0.5 rounded bg-light-surface border border-light-outline font-mono text-body-sm text-light-primary">
                {noticeId}
              </code>{' '}
              does not exist or may have been archived.
            </>
          ) : (
            'The requested public notice could not be found.'
          )}
        </p>
      </div>

      {onNavigateBack && (
        <div className="pt-2">
          <button
            type="button"
            onClick={onNavigateBack}
            className="inline-flex items-center gap-2 px-4 py-2 rounded text-label-md font-semibold bg-light-primary text-light-on-primary hover:bg-light-primary-hover transition-colors shadow-sm"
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
                d="M10 19l-7-7m0 0l7-7m-7 7h18"
              />
            </svg>
            Return to Notices Feed
          </button>
        </div>
      )}
    </div>
  );
};
