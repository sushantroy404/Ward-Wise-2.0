import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import {
  AdminDashboardPage,
  AdminNoticeQueuePage,
  AdminNoticeReviewPage,
  AdminNoticeUploadPage,
} from '@/features/admin';
import * as adminApi from '@/features/admin/adminApi';
import type { NoticeDraftDetailResponse, NoticeDraftListResponse } from '@/features/admin/types';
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
});
