import React from 'react';

export interface GeminiVerificationCardProps {
  backgroundContext: string;
  claimsWorthVerifying: string;
  disclaimer?: string;
}

export const GeminiVerificationCard: React.FC<GeminiVerificationCardProps> = ({
  backgroundContext,
  claimsWorthVerifying,
  disclaimer,
}) => {
  return (
    <section className="bg-light-surface-container border border-light-outline rounded shadow-sm p-lg flex flex-col gap-sm">
      <div className="p-md rounded bg-light-surface-hover border border-light-outline">
        <h2 className="font-label text-label-md text-light-on-surface mb-xs">
          Background Context
        </h2>
        <p className="font-body text-body-sm text-light-on-surface-variant leading-relaxed">
          {backgroundContext}
        </p>
      </div>

      <div className="pt-xs">
        <h2 className="flex items-center gap-xs font-label text-label-md text-light-on-surface mb-xs">
          <span className="material-symbols-outlined text-[16px] text-amber" aria-hidden="true">
            fact_check
          </span>
          <span>Claims Worth Verifying</span>
        </h2>
        <p className="font-body text-body-sm text-light-on-surface-variant leading-relaxed">
          {claimsWorthVerifying}
        </p>
      </div>

      {disclaimer && (
        <div className="pt-xs mt-xs border-t border-light-outline/60">
          <p className="font-label text-label-xs text-light-on-surface-variant italic">
            * {disclaimer}
          </p>
        </div>
      )}
    </section>
  );
};
