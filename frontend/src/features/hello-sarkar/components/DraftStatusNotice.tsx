import React from 'react';

export const DraftStatusNotice: React.FC = () => {
  return (
    <section className="bg-light-surface-container border border-light-outline rounded shadow-sm px-lg py-md flex items-start gap-sm">
      <span
        className="material-symbols-outlined text-[20px] text-amber shrink-0 mt-0.5"
        aria-hidden="true"
      >
        info
      </span>
      <p className="font-body text-body-sm text-light-on-surface leading-relaxed">
        <strong>Draft status only:</strong> This form organizes details from your community post for preparation. Your grievance is not officially submitted or stored in a government database until you review and complete final submission on the official Hello Sarkar portal.
      </p>
    </section>
  );
};
