import React, { useState } from 'react';
import { HelloSarkarHeader } from '../components/HelloSarkarHeader';
import { DraftStatusNotice } from '../components/DraftStatusNotice';
import { GrievanceForm } from '../components/GrievanceForm';
import { HandoffChecklist } from '../components/HandoffChecklist';
import { SourcePostExcerptCard } from '../components/SourcePostExcerptCard';
import { mockHelloSarkarData } from '../mockData';
import { HelloSarkarInitialData, GrievanceFormData } from '../types';

export interface HelloSarkarPageProps {
  /**
   * Optional post ID to support decoupled mounting prior to router setup
   */
  postId?: string;
  initialData?: HelloSarkarInitialData;
  onNavigateBack?: () => void;
  onHandoffComplete?: (draft: GrievanceFormData) => void;
}

export const HelloSarkarPage: React.FC<HelloSarkarPageProps> = ({
  postId = 'post-araniko-401',
  initialData = mockHelloSarkarData,
  onNavigateBack,
  onHandoffComplete,
}) => {
  const [data] = useState<HelloSarkarInitialData>(initialData);
  const [handoffModalOpen, setHandoffModalOpen] = useState<boolean>(false);
  const [submittedDraft, setSubmittedDraft] = useState<GrievanceFormData | null>(null);

  const handleDefaultBack = () => {
    if (onNavigateBack) {
      onNavigateBack();
    } else if (typeof window !== 'undefined' && window.history.length > 1) {
      window.history.back();
    }
  };

  const handleSaveDraft = (draft: GrievanceFormData) => {
    // Demonstration draft persistence
    setSubmittedDraft(draft);
  };

  const handleProceedToPortal = (draft: GrievanceFormData) => {
    setSubmittedDraft(draft);
    setHandoffModalOpen(true);
    if (onHandoffComplete) {
      onHandoffComplete(draft);
    }
  };

  return (
    <div className="w-full max-w-[1680px] mx-auto px-md sm:px-lg py-md flex flex-col gap-md">
      {/* Top Header Card */}
      <HelloSarkarHeader
        title="Prepare Grievance for Hello Sarkar"
        subtitle={`Civic handoff for community post #${postId}`}
        stepText="Step 2 of 2 · Review"
        onBack={handleDefaultBack}
      />

      {/* Main Grievance Preparation & Right Reference Layout */}
      <div className="flex flex-col xl:flex-row items-start gap-md">
        {/* Central Grievance Preparation Column */}
        <main className="flex-1 min-w-0 w-full flex flex-col gap-md">
          {/* Draft Status Disclaimer Banner */}
          <DraftStatusNotice />

          {/* Structured Grievance Form */}
          <GrievanceForm
            categories={data.categories}
            authoritySuggestions={data.authoritySuggestions}
            initialValues={data.defaultValues}
            evidence={data.evidence}
            onSaveDraft={handleSaveDraft}
            onProceedToPortal={handleProceedToPortal}
          />
        </main>

        {/* Right Reference Column (Sticky on XL screens) */}
        <aside
          aria-label="Handoff Reference"
          className="w-full xl:w-[320px] shrink-0 flex flex-col gap-md xl:sticky xl:top-[68px]"
        >
          {/* Handoff Checklist */}
          <HandoffChecklist items={data.checklist} />

          {/* Source Post Summary Excerpt */}
          <SourcePostExcerptCard post={data.sourcePost} />
        </aside>
      </div>

      {/* Safe Portal Handoff Modal (Explains External Portal Registration) */}
      {handoffModalOpen && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="handoff-dialog-title"
          className="fixed inset-0 z-50 flex items-center justify-center p-md bg-light-on-surface/40 backdrop-blur-sm"
        >
          <div className="bg-light-surface-container border border-light-outline rounded shadow-lg max-w-[520px] w-full p-lg flex flex-col gap-md">
            <div className="flex items-start gap-sm">
              <span className="material-symbols-outlined text-[24px] text-light-primary shrink-0 mt-0.5" aria-hidden="true">
                account_balance
              </span>
              <div className="min-w-0">
                <h2 id="handoff-dialog-title" className="font-title text-title-md text-light-on-surface">
                  Ready for Official Hello Sarkar Portal
                </h2>
                <p className="font-body text-body-sm text-light-on-surface-variant">
                  Government of Nepal civic gateway handoff
                </p>
              </div>
            </div>

            <div className="p-md rounded bg-light-surface-hover border border-light-outline flex flex-col gap-xs font-body text-body-sm text-light-on-surface">
              <p>
                <strong>Draft Data Prepared:</strong> Details for{' '}
                <span className="font-semibold text-light-primary">
                  {submittedDraft?.authority || data.defaultValues.authority}
                </span>{' '}
                ({submittedDraft?.ward || data.defaultValues.ward}) have been formatted.
              </p>
              <p className="text-light-on-surface-variant">
                <strong>Next Step:</strong> Official portal integration is pending. When live, you will be redirected to complete identity verification and receive your official Government Grievance Tracking Number on Hello Sarkar.
              </p>
            </div>

            <div className="flex items-center justify-end gap-sm pt-xs border-t border-light-outline">
              <button
                type="button"
                onClick={() => setHandoffModalOpen(false)}
                className="py-sm px-lg rounded bg-light-surface-hover text-light-on-surface border border-light-outline font-body font-semibold hover:bg-light-outline transition-colors duration-state-change focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-primary"
              >
                Close Preview
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default HelloSarkarPage;
