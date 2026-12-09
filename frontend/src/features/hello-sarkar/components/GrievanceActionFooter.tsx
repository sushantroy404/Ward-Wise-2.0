import React from 'react';

export interface GrievanceActionFooterProps {
  onSaveDraft: () => void;
  onProceed: () => void;
  isSavingDraft?: boolean;
}

export const GrievanceActionFooter: React.FC<GrievanceActionFooterProps> = ({
  onSaveDraft,
  onProceed,
  isSavingDraft = false,
}) => {
  return (
    <div className="flex flex-wrap items-center justify-end gap-sm pt-md border-t border-light-outline">
      <button
        type="button"
        onClick={onSaveDraft}
        disabled={isSavingDraft}
        className="inline-flex items-center justify-center py-sm px-lg rounded bg-light-surface-hover text-light-on-surface border border-light-outline font-body font-semibold hover:bg-light-outline transition-colors duration-state-change disabled:opacity-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-primary"
      >
        {isSavingDraft ? 'Saving Draft...' : 'Save Draft'}
      </button>

      <button
        type="button"
        onClick={onProceed}
        className="inline-flex items-center justify-center gap-xs py-sm px-lg rounded bg-light-primary text-light-on-primary font-body font-semibold hover:opacity-95 transition-opacity duration-state-change focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-primary"
      >
        <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
          open_in_new
        </span>
        <span>Proceed to Official Hello Sarkar Portal</span>
      </button>
    </div>
  );
};
