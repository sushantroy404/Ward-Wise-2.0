import React from 'react';
import { GovernmentNotice } from '../types';

interface NoticeContentProps {
  notice: GovernmentNotice;
}

export const NoticeContent: React.FC<NoticeContentProps> = ({ notice }) => {
  return (
    <article className="bg-light-surface-container rounded-lg border border-light-outline p-6 shadow-sm space-y-6">
      {/* Notice Declaration & Executive Overview */}
      <div className="space-y-3">
        <h2 className="text-title-lg font-display font-bold text-light-on-surface border-b border-light-outline/60 pb-2">
          Public Announcement
        </h2>
        <p className="text-body-md text-light-on-surface leading-relaxed text-justify">
          {notice.description}
        </p>
      </div>

      {/* Structured Directives / Citizen Advisory */}
      <div className="bg-light-surface rounded-lg border border-light-outline p-4 space-y-3">
        <h3 className="text-title-md font-body font-semibold text-light-on-surface flex items-center gap-2">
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
              d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
            />
          </svg>
          Important Directives & Citizen Guidance
        </h3>

        <ul className="space-y-2 text-body-sm text-light-on-surface-variant list-disc list-inside">
          <li>
            Affected ward residents and road users are advised to plan transit routes in advance.
          </li>
          <li>
            Inquiries or urgent concerns regarding this advisory can be communicated to the issuing
            department via the official contact information listed in the metadata section.
          </li>
          <li>
            This announcement constitutes an official administrative release under relevant local
            governance regulations and remains effective throughout its validity period.
          </li>
        </ul>
      </div>

      {/* Affected Areas & Timeline */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
        <div className="p-3.5 rounded bg-light-surface/60 border border-light-outline/50 space-y-1">
          <span className="text-label-xs font-semibold uppercase tracking-wider text-light-on-surface-variant">
            Target / Affected Group
          </span>
          <p className="text-body-sm text-light-on-surface font-medium">
            {notice.wardNumber
              ? `Residents, local businesses, and transit users within Ward No. ${notice.wardNumber}`
              : 'General Public and concerned municipal institutions'}
          </p>
        </div>

        <div className="p-3.5 rounded bg-light-surface/60 border border-light-outline/50 space-y-1">
          <span className="text-label-xs font-semibold uppercase tracking-wider text-light-on-surface-variant">
            Effective Horizon
          </span>
          <p className="text-body-sm text-light-on-surface font-medium">
            {notice.publishedDate} {notice.expiryDate ? `until ${notice.expiryDate}` : '(Open duration)'}
          </p>
        </div>
      </div>
    </article>
  );
};
