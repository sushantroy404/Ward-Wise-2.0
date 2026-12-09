import React from 'react';
import { GovernmentNotice } from '../types';

interface NoticeMetadataCardProps {
  notice: GovernmentNotice;
}

export const NoticeMetadataCard: React.FC<NoticeMetadataCardProps> = ({ notice }) => {
  return (
    <aside className="bg-light-surface-container rounded-lg border border-light-outline p-5 shadow-sm space-y-4">
      <div className="flex items-center gap-2 pb-2 border-b border-light-outline/60 text-light-primary">
        <svg
          className="w-4 h-4 shrink-0"
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
          aria-hidden="true"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth="2"
            d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
          />
        </svg>
        <h2 className="text-title-md font-body font-semibold text-light-on-surface">
          Notice Record Details
        </h2>
      </div>

      <dl className="space-y-3 text-body-sm">
        {/* Issuing Authority */}
        <div>
          <dt className="text-label-xs font-semibold uppercase tracking-wider text-light-on-surface-variant">
            Issuing Authority
          </dt>
          <dd className="font-medium text-light-on-surface mt-0.5">
            {notice.issuingAuthority}
          </dd>
          {notice.department && (
            <dd className="text-label-xs text-light-on-surface-variant">
              {notice.department}
            </dd>
          )}
        </div>

        {/* Reference & Gazette */}
        <div>
          <dt className="text-label-xs font-semibold uppercase tracking-wider text-light-on-surface-variant">
            Official Reference Number
          </dt>
          <dd className="font-mono text-label-md text-light-primary font-semibold mt-0.5 select-all">
            {notice.referenceNumber}
          </dd>
        </div>

        {/* Publication Timeline */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-1 gap-2 pt-1 border-t border-light-outline/40">
          <div>
            <dt className="text-label-xs font-semibold uppercase tracking-wider text-light-on-surface-variant">
              Published Date
            </dt>
            <dd className="font-medium text-light-on-surface mt-0.5">
              {notice.publishedDate}
            </dd>
          </div>

          <div>
            <dt className="text-label-xs font-semibold uppercase tracking-wider text-light-on-surface-variant">
              Valid / Effective Until
            </dt>
            <dd className="font-medium text-light-on-surface mt-0.5">
              {notice.expiryDate ? notice.expiryDate : 'Until further executive notice'}
            </dd>
          </div>
        </div>

        {/* Location & Jurisdiction */}
        {(notice.location || notice.wardNumber) && (
          <div className="pt-1 border-t border-light-outline/40">
            <dt className="text-label-xs font-semibold uppercase tracking-wider text-light-on-surface-variant">
              Jurisdiction & Affected Area
            </dt>
            <dd className="font-medium text-light-on-surface mt-0.5">
              {notice.location || `Ward ${notice.wardNumber}`}
            </dd>
          </div>
        )}

        {/* Official Contact Info */}
        {(notice.contactPhone || notice.contactEmail) && (
          <div className="pt-2 border-t border-light-outline/40 space-y-1">
            <dt className="text-label-xs font-semibold uppercase tracking-wider text-light-on-surface-variant">
              Public Inquiries
            </dt>
            {notice.contactPhone && (
              <dd className="flex items-center gap-1.5 text-light-on-surface">
                <svg
                  className="w-3.5 h-3.5 text-light-primary shrink-0"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                  aria-hidden="true"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth="2"
                    d="M3 5a2 2 0 012-2h3.28a1 1 0 01.948.684l1.498 4.493a1 1 0 01-.502 1.21l-2.257 1.13a11.042 11.042 0 005.516 5.516l1.13-2.257a1 1 0 011.21-.502l4.493 1.498a1 1 0 01.684.949V19a2 2 0 01-2 2h-1C9.716 21 3 14.284 3 6V5z"
                  />
                </svg>
                <span>{notice.contactPhone}</span>
              </dd>
            )}
            {notice.contactEmail && (
              <dd className="flex items-center gap-1.5 text-light-on-surface truncate">
                <svg
                  className="w-3.5 h-3.5 text-light-primary shrink-0"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                  aria-hidden="true"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth="2"
                    d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"
                  />
                </svg>
                <span className="truncate">{notice.contactEmail}</span>
              </dd>
            )}
          </div>
        )}
      </dl>
    </aside>
  );
};
