import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import {
  AdminAuditActivityPage,
  AdminDashboardPage,
  AdminNoticeQueuePage,
  AdminNoticeReviewPage,
  AdminNoticeUploadPage,
  AdminPublicationHistoryPage,
} from '@/features/admin';
import * as adminApi from '@/features/admin/adminApi';
import type {
  GovernmentNoticeItem,
  NoticeAuditLogItem,
  NoticeDraftDetailResponse,
  NoticeDraftListResponse,
} from '@/features/admin/types';
import { useAuth } from '@/features/auth';

vi.mock('@/features/auth', () => ({
  useAuth: vi.fn(),
}));

const mockedUseAuth = vi.mocked(useAuth);

function setAdminUser(id = 'admin-1', role: 'ward_official' | 'municipality_admin' = 'municipality_admin') {
  mockedUseAuth.mockReturnValue({
    user: {
      id,
      email: 'admin@wardwise.np',
      username: 'admin_user',
      full_name: 'Admin User',
      role,
      is_active: true,
      is_verified: true,
      created_at: '2026-01-01T00:00:00Z',
      updated_at: '2026-01-01T00:00:00Z',
    },
    isAuthenticated: true,
    isLoading: false,
    login: vi.fn(),
    logout: vi.fn(),
    refreshUser: vi.fn(),
    error: null,
    clearError: vi.fn(),
  });
}

const sampleDraftDetail: NoticeDraftDetailResponse = {
  id: 'draft-1',
  title_nepali: 'वडा ३ को सूचना',
  title_english: 'Ward 3 Health Camp',
  category: 'health',
  ward_number: 3,
  issuer: 'Ward 3 Office',
  published_date_bs: '2081-05-15',
  published_date_ad: null,
  priority: 'normal',
  status: 'drafted',
  extraction_id: 'ext-1',
  created_by_user_id: 'creator-1',
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
  summary_nepali: 'स्वास्थ्य शिविर',
  summary_english: 'Free health camp',
  document: {
    id: 'doc-1',
    filename: 'notice.pdf',
    mime_type: 'application/pdf',
    file_size_bytes: 1024,
    checksum_sha256: 'abc123',
    uploaded_at: '2026-01-01T00:00:00Z',
  },
  extraction: {
    id: 'ext-1',
    document_id: 'doc-1',
    ai_provider: 'gemini',
    model_version: 'gemini-2.5-flash',
    raw_ocr_text: 'Ward 3 Health Camp OCR text',
    extracted_fields: { title: 'Ward 3 Health Camp' },
    confidence_scores: { title: 0.95 },
    extraction_warnings: ['Low confidence on date'],
    created_at: '2026-01-01T00:00:00Z',
  },
  reviews: [],
  publication: {
    is_published: false,
    published_notice_id: null,
    canonical_post_id: null,
    published_at: null,
  },
};

describe('Admin Portal (Phases 2-4)', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    setAdminUser();
  });

  it('renders AdminDashboardPage with navigation links', () => {
    render(
      <MemoryRouter initialEntries={['/admin']}>
        <AdminDashboardPage />
      </MemoryRouter>,
    );
    expect(screen.getByText('Administrative Overview')).toBeInTheDocument();
    expect(screen.getByText('Open Notice Queue')).toBeInTheDocument();
    expect(screen.getByText('Upload New Notice')).toBeInTheDocument();
  });

  it('renders NoticeQueuePage with drafts and empty state', async () => {
    const listResp: NoticeDraftListResponse = {
      items: [sampleDraftDetail],
      total: 1,
      page: 1,
      limit: 20,
      pages: 1,
    };
    vi.spyOn(adminApi, 'listNoticeDrafts').mockResolvedValueOnce(listResp);

    render(
      <MemoryRouter initialEntries={['/admin/notices']}>
        <AdminNoticeQueuePage />
      </MemoryRouter>,
    );

    expect(await screen.findByText('Ward 3 Health Camp')).toBeInTheDocument();
    expect(screen.getByText('Ward 3 Office')).toBeInTheDocument();
  });

  it('validates invalid file type and uploads valid PDF + triggers OCR', async () => {
    vi.spyOn(adminApi, 'uploadNoticeDocument').mockResolvedValueOnce({
      document_id: 'doc-99',
      filename: 'notice.pdf',
      storage_path: 'private/doc-99',
      mime_type: 'application/pdf',
      file_size_bytes: 500,
      checksum_sha256: 'deadbeef',
      uploaded_at: '2026-01-01T00:00:00Z',
    });
    vi.spyOn(adminApi, 'processNoticeOcr').mockResolvedValueOnce({
      job_id: 'job-1',
      document_id: 'doc-99',
      status: 'processing',
    });

    render(
      <MemoryRouter initialEntries={['/admin/upload']}>
        <AdminNoticeUploadPage />
      </MemoryRouter>,
    );

    const input = screen.getByLabelText('Notice Document') as HTMLInputElement;
    const badFile = new File(['hello'], 'malware.exe', { type: 'application/x-msdownload' });
    fireEvent.change(input, { target: { files: [badFile] } });
    expect(screen.getByRole('alert')).toHaveTextContent('Unsupported file type');

    const goodFile = new File(['%PDF-1.4'], 'notice.pdf', { type: 'application/pdf' });
    fireEvent.change(input, { target: { files: [goodFile] } });
    fireEvent.click(screen.getByRole('button', { name: /Upload & Process OCR/i }));

    expect(await screen.findByText(/Document uploaded: notice.pdf/)).toBeInTheDocument();
    expect(screen.getByText(/Job job-1/)).toBeInTheDocument();
  });

  it('enforces separation of duties and requires publish confirmation', async () => {
    // Same user as creator -> Approve disabled
    setAdminUser('creator-1');
    const inReviewDraft: NoticeDraftDetailResponse = {
      ...sampleDraftDetail,
      status: 'in_review',
    };
    vi.spyOn(adminApi, 'getNoticeDraft').mockResolvedValueOnce(inReviewDraft);

    render(
      <MemoryRouter initialEntries={['/admin/notices/draft-1']}>
        <Routes>
          <Route path="/admin/notices/:draftId" element={<AdminNoticeReviewPage />} />
        </Routes>
      </MemoryRouter>,
    );

    expect(await screen.findByText(/Separation of duties/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Approve' })).toBeDisabled();

    // Different user on approved draft -> Publish preview & confirm
    setAdminUser('publisher-2');
    const approvedDraft: NoticeDraftDetailResponse = {
      ...sampleDraftDetail,
      status: 'approved',
    };
    const publishedDraft: NoticeDraftDetailResponse = {
      ...approvedDraft,
      status: 'published',
      publication: {
        is_published: true,
        published_notice_id: 'notice-1',
        canonical_post_id: 'post-1',
        published_at: '2026-01-01T00:00:00Z',
      },
    };
    vi.spyOn(adminApi, 'getNoticeDraft').mockResolvedValueOnce(approvedDraft);
    const pubSpy = vi.spyOn(adminApi, 'publishNoticeDraft').mockResolvedValueOnce(publishedDraft);

    render(
      <MemoryRouter initialEntries={['/admin/notices/draft-1']}>
        <Routes>
          <Route path="/admin/notices/:draftId" element={<AdminNoticeReviewPage />} />
        </Routes>
      </MemoryRouter>,
    );

    const previewBtn = await screen.findByRole('button', { name: 'Official Publication Preview' });
    fireEvent.click(previewBtn);
    fireEvent.click(screen.getByRole('button', { name: 'Confirm & Publish Officially' }));

    await waitFor(() => expect(pubSpy).toHaveBeenCalledWith('draft-1'));
    expect(await screen.findByText(/Published Officially/)).toBeInTheDocument();
  });

  it('renders AdminPublicationHistoryPage with published notices, feed linkage, and filters', async () => {
    const publishedList: GovernmentNoticeItem[] = [
      {
        id: 'notice-uuid-1',
        title_nepali: 'वडा ३ खानेपानी सूचना',
        title_english: 'Ward 3 Water Notice',
        category: 'infrastructure',
        ward_number: 3,
        issuer: 'Ward 3 Water Committee',
        published_date_bs: '2081-05-20',
        published_date_ad: '2026-09-05T00:00:00Z',
        summary_nepali: 'पानी आपूर्ति तालिका',
        summary_english: 'Water schedule update',
        priority: 'high',
        status: 'published',
        original_document_id: 'doc-1',
        published_by_user_id: 'publisher-2',
        published_at: '2026-09-05T10:00:00Z',
        created_at: '2026-09-05T09:00:00Z',
        updated_at: '2026-09-05T10:00:00Z',
        canonical_post_id: 'post-canonical-1234',
      },
    ];

    const listSpy = vi.spyOn(adminApi, 'listPublishedNotices').mockResolvedValue(publishedList);

    render(
      <MemoryRouter initialEntries={['/admin/history']}>
        <AdminPublicationHistoryPage />
      </MemoryRouter>,
    );

    expect(await screen.findByText('वडा ३ खानेपानी सूचना')).toBeInTheDocument();
    expect(screen.getByText('Ward 3 Water Notice')).toBeInTheDocument();
    expect(screen.getByText('Ward 3 Water Committee')).toBeInTheDocument();
    expect(screen.getByText('publisher-2')).toBeInTheDocument();
    expect(screen.getByText(/Post: post-can/)).toBeInTheDocument();

    // Test filter input and submission
    const wardInput = screen.getByLabelText('Ward Number');
    fireEvent.change(wardInput, { target: { value: '3' } });
    fireEvent.click(screen.getByRole('button', { name: 'Filter' }));

    await waitFor(() => {
      expect(listSpy).toHaveBeenCalledWith(expect.objectContaining({ ward_number: 3 }));
    });
  });

  it('renders AdminAuditActivityPage with notice audit trail and status transitions', async () => {
    const auditEvents: NoticeAuditLogItem[] = [
      {
        id: 'audit-1',
        notice_id: 'notice-uuid-1',
        actor_id: 'creator-1',
        from_status: 'drafted',
        to_status: 'in_review',
        reason: 'Submitted for administrative review',
        request_id: 'req-001',
        extra_metadata: { updated_fields: ['title_nepali'] },
        timestamp: '2026-09-05T09:15:00Z',
      },
      {
        id: 'audit-2',
        notice_id: 'notice-uuid-1',
        actor_id: 'reviewer-2',
        from_status: 'in_review',
        to_status: 'approved',
        reason: 'Approved for official municipal publication',
        request_id: 'req-002',
        extra_metadata: null,
        timestamp: '2026-09-05T09:45:00Z',
      },
    ];

    vi.spyOn(adminApi, 'listPublishedNotices').mockResolvedValueOnce([]);
    const auditSpy = vi.spyOn(adminApi, 'getNoticeAuditTrail').mockResolvedValueOnce(auditEvents);

    render(
      <MemoryRouter initialEntries={['/admin/audit?notice_id=notice-uuid-1']}>
        <AdminAuditActivityPage />
      </MemoryRouter>,
    );

    expect(await screen.findByText(/Audit Trail for/)).toBeInTheDocument();
    expect(await screen.findByText('Submitted for administrative review')).toBeInTheDocument();
    expect(screen.getByText('Approved for official municipal publication')).toBeInTheDocument();
    expect(screen.getByText('creator-1')).toBeInTheDocument();
    expect(screen.getByText('reviewer-2')).toBeInTheDocument();
    expect(screen.getByText('req-001')).toBeInTheDocument();
    expect(auditSpy).toHaveBeenCalledWith('notice-uuid-1');
  });
});
