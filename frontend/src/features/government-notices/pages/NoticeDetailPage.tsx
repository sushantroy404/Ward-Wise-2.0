import React, { useMemo } from 'react';
import { GovernmentNotice } from '../types';
import { MOCK_GOVERNMENT_NOTICES } from '../mockData';
import { NoticeDetailHeader } from '../components/NoticeDetailHeader';
import { NoticeMetadataCard } from '../components/NoticeMetadataCard';
import { NoticeContent } from '../components/NoticeContent';
import { NoticeAttachmentList } from '../components/NoticeAttachmentList';
import { NoticeShareActions } from '../components/NoticeShareActions';
import { RelatedNotices } from '../components/RelatedNotices';
import { NoticeNotFound } from '../components/NoticeNotFound';

export interface NoticeDetailPageProps {
  noticeId?: string;
  allNotices?: GovernmentNotice[];
  onNavigateBack?: () => void;
  onNavigateToNotice?: (noticeId: string) => void;
}

export const NoticeDetailPage: React.FC<NoticeDetailPageProps> = ({
  noticeId,
  allNotices = MOCK_GOVERNMENT_NOTICES,
  onNavigateBack,
  onNavigateToNotice,
}) => {
  // Resolve notice by noticeId or fallback to the first notice if no ID is passed (demo mode)
  const currentNotice = useMemo(() => {
    if (!noticeId) {
      return allNotices[0] || null;
    }
    return allNotices.find((n) => n.id === noticeId) || null;
  }, [noticeId, allNotices]);

  if (!currentNotice) {
    return (
      <main className="min-h-screen bg-light-surface text-light-on-surface py-10 px-4 sm:px-6 lg:px-8">
        <div className="max-w-3xl mx-auto">
          <NoticeNotFound noticeId={noticeId} onNavigateBack={onNavigateBack} />
        </div>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-light-surface text-light-on-surface py-6 px-4 sm:px-6 lg:px-8">
      <div className="max-w-5xl mx-auto space-y-6">
        {/* Navigation & Header */}
        <NoticeDetailHeader
          notice={currentNotice}
          onNavigateBack={onNavigateBack}
        />

        {/* 2-Column Responsive Layout: Content + Metadata Sidebar */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-start">
          {/* Main Notice Body (2 cols on lg) */}
          <div className="lg:col-span-2 space-y-6">
            <NoticeContent notice={currentNotice} />

            <NoticeAttachmentList
              attachmentsCount={currentNotice.attachmentsCount}
              referenceNumber={currentNotice.referenceNumber}
            />

            <NoticeShareActions
              notice={currentNotice}
              onNavigateBack={onNavigateBack}
            />
          </div>

          {/* Sidebar Area (1 col on lg) */}
          <aside className="space-y-6">
            <NoticeMetadataCard notice={currentNotice} />

            <RelatedNotices
              currentNotice={currentNotice}
              allNotices={allNotices}
              onSelectNotice={onNavigateToNotice}
            />
          </aside>
        </div>

        {/* Civic Transparency Footer */}
        <footer className="pt-6 pb-8 border-t border-light-outline text-center space-y-1">
          <p className="text-label-xs text-light-on-surface-variant/80">
            WardWise 2.0 Civic Information Service • Official notices published for citizen awareness.
          </p>
          <p className="text-[11px] text-light-on-surface-variant/60">
            Official seal & verification authority: {currentNotice.issuingAuthority}.
          </p>
        </footer>
      </div>
    </main>
  );
};
