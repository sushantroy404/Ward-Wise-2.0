import React, { useState } from 'react';
import { GovernmentNotice } from '../types';

interface NoticeShareActionsProps {
  notice: GovernmentNotice;
  onNavigateBack?: () => void;
}

export const NoticeShareActions: React.FC<NoticeShareActionsProps> = ({
  notice,
  onNavigateBack,
}) => {
  const [copied, setCopied] = useState(false);
  const [shared, setShared] = useState(false);

  const handleCopyRef = async () => {
    try {
      if (navigator?.clipboard?.writeText) {
        await navigator.clipboard.writeText(notice.referenceNumber);
        setCopied(true);
        setTimeout(() => setCopied(false), 2500);
      } else {
        setCopied(true);
        setTimeout(() => setCopied(false), 2500);
      }
    } catch {
      setCopied(true);
      setTimeout(() => setCopied(false), 2500);
    }
  };

  const handleShare = async () => {
    if (typeof navigator !== 'undefined' && navigator.share) {
      try {
        await navigator.share({
          title: notice.title,
          text: `Official Notice: ${notice.title} (Ref: ${notice.referenceNumber})`,
          url: typeof window !== 'undefined' ? window.location.href : '',
        });
        return;
      } catch {
        // User cancelled or unsupported; fallback to confirmation badge
      }
    }
    // Safe non-blocking feedback
    setShared(true);
    setTimeout(() => setShared(false), 2500);
  };

  const handlePrint = () => {
    if (typeof window !== 'undefined' && window.print) {
      window.print();
    }
  };

  return (
    <div className="bg-light-surface-container rounded-lg border border-light-outline p-5 shadow-sm space-y-3">
      <h3 className="text-title-md font-body font-semibold text-light-on-surface">
        Notice Actions & Tools
      </h3>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 text-label-md">
        {/* Copy Reference */}
        <button
          type="button"
          onClick={handleCopyRef}
          className="flex items-center justify-center gap-1.5 px-3 py-2 rounded bg-light-surface border border-light-outline hover:border-light-primary text-light-on-surface font-semibold transition-colors"
        >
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
              d="M8 5H6a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2v-1M8 5a2 2 0 002 2h2a2 2 0 002-2M8 5a2 2 0 012-2h2a2 2 0 012 2m0 0h2a2 2 0 012 2v3m2 4H10m0 0l3-3m-3 3l3 3"
            />
          </svg>
          <span>{copied ? 'Copied Ref!' : 'Copy Ref No.'}</span>
        </button>

        {/* Share Notice */}
        <button
          type="button"
          onClick={handleShare}
          className="flex items-center justify-center gap-1.5 px-3 py-2 rounded bg-light-surface border border-light-outline hover:border-light-primary text-light-on-surface font-semibold transition-colors"
        >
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
              d="M8.684 13.342C8.886 12.938 9 12.482 9 12c0-.482-.114-.938-.316-1.342m0 2.684a3 3 0 110-2.684m0 2.684l6.632 3.316m-6.632-6l6.632-3.316m0 0a3 3 0 105.367-2.684 3 3 0 00-5.367 2.684zm0 9.316a3 3 0 105.368 2.684 3 3 0 00-5.368-2.684z"
            />
          </svg>
          <span>{shared ? 'Link Ready!' : 'Share Notice'}</span>
        </button>

        {/* Print / Save Notice */}
        <button
          type="button"
          onClick={handlePrint}
          className="flex items-center justify-center gap-1.5 px-3 py-2 rounded bg-light-surface border border-light-outline hover:border-light-primary text-light-on-surface font-semibold transition-colors"
        >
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
              d="M17 17h2a2 2 0 002-2v-4a2 2 0 00-2-2H5a2 2 0 00-2 2v4a2 2 0 002 2h2m2 4h6a2 2 0 002-2v-4a2 2 0 00-2-2H9a2 2 0 00-2 2v4a2 2 0 002 2zm8-12V5a2 2 0 00-2-2H9a2 2 0 00-2 2v4h10z"
            />
          </svg>
          <span>Print / PDF</span>
        </button>
      </div>

      {onNavigateBack && (
        <div className="pt-2 border-t border-light-outline/40">
          <button
            type="button"
            onClick={onNavigateBack}
            className="w-full text-center py-2 text-label-xs font-semibold text-light-primary hover:underline"
          >
            ← Return to Government Notices Feed
          </button>
        </div>
      )}
    </div>
  );
};
