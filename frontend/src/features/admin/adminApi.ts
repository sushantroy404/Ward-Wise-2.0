import {
  ApiError,
  apiRequest,
  getApiBaseUrl,
  getStoredAccessToken,
} from '@/services/apiClient';
import type {
  GovernmentNoticeItem,
  NoticeAuditLogItem,
  NoticeDraftDetailResponse,
  NoticeDraftListResponse,
  NoticeDraftStatus,
  NoticeDraftUpdatePayload,
  NoticeProcessOcrResponse,
  NoticeUploadResponse,
} from './types';

export interface ListDraftsParams {
  status?: NoticeDraftStatus | '';
  ward_number?: number;
  page?: number;
  limit?: number;
}

export async function listNoticeDrafts(
  params: ListDraftsParams = {},
): Promise<NoticeDraftListResponse> {
  const search = new URLSearchParams();
  if (params.status) search.set('status', params.status);
  if (params.ward_number !== undefined) search.set('ward_number', String(params.ward_number));
  if (params.page !== undefined) search.set('page', String(params.page));
  if (params.limit !== undefined) search.set('limit', String(params.limit));
  const qs = search.toString();
  return apiRequest<NoticeDraftListResponse>(`/notices/drafts${qs ? `?${qs}` : ''}`);
}

export async function getNoticeDraft(draftId: string): Promise<NoticeDraftDetailResponse> {
  return apiRequest<NoticeDraftDetailResponse>(`/notices/drafts/${encodeURIComponent(draftId)}`);
}

export async function updateNoticeDraft(
  draftId: string,
  payload: NoticeDraftUpdatePayload,
): Promise<NoticeDraftDetailResponse> {
  return apiRequest<NoticeDraftDetailResponse>(`/notices/drafts/${encodeURIComponent(draftId)}`, {
    method: 'PATCH',
    body: payload,
  });
}

export async function uploadNoticeDocument(file: File): Promise<NoticeUploadResponse> {
  const formData = new FormData();
  formData.append('file', file);

  const token = getStoredAccessToken();
  const headers: Record<string, string> = {};
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${getApiBaseUrl()}/notices/upload-document`, {
    method: 'POST',
    headers,
    body: formData,
  });

  if (!response.ok) {
    let detail = response.statusText || `Upload failed (${response.status})`;
    try {
      const data = (await response.json()) as { detail?: string };
      if (data.detail) detail = data.detail;
    } catch {
      // ignore json parse error
    }
    throw new ApiError(response.status, detail);
  }

  return (await response.json()) as NoticeUploadResponse;
}

export async function processNoticeOcr(documentId: string): Promise<NoticeProcessOcrResponse> {
  return apiRequest<NoticeProcessOcrResponse>(
    `/notices/${encodeURIComponent(documentId)}/process-ocr`,
    { method: 'POST' },
  );
}

export async function submitDraftForReview(draftId: string): Promise<NoticeDraftDetailResponse> {
  return apiRequest<NoticeDraftDetailResponse>(
    `/notices/drafts/${encodeURIComponent(draftId)}/submit-review`,
    { method: 'POST' },
  );
}

export async function decideNoticeDraft(
  draftId: string,
  decision: 'approved' | 'rejected',
  feedbackNotes?: string,
): Promise<NoticeDraftDetailResponse> {
  return apiRequest<NoticeDraftDetailResponse>(
    `/notices/drafts/${encodeURIComponent(draftId)}/decide`,
    {
      method: 'POST',
      body: { decision, feedback_notes: feedbackNotes || null },
    },
  );
}

export async function publishNoticeDraft(
  draftId: string,
): Promise<NoticeDraftDetailResponse> {
  return apiRequest<NoticeDraftDetailResponse>(
    `/notices/publish/${encodeURIComponent(draftId)}`,
    { method: 'POST' },
  );
}

export interface ListPublishedNoticesParams {
  ward_number?: number;
  authority?: string;
  limit?: number;
  offset?: number;
}

export async function listPublishedNotices(
  params: ListPublishedNoticesParams = {},
): Promise<GovernmentNoticeItem[]> {
  const search = new URLSearchParams();
  if (params.ward_number !== undefined) search.set('ward_number', String(params.ward_number));
  if (params.authority) search.set('authority', params.authority);
  if (params.limit !== undefined) search.set('limit', String(params.limit));
  if (params.offset !== undefined) search.set('offset', String(params.offset));
  const qs = search.toString();
  return apiRequest<GovernmentNoticeItem[]>(`/notices${qs ? `?${qs}` : ''}`);
}

export async function getPublishedNotice(noticeId: string): Promise<GovernmentNoticeItem> {
  return apiRequest<GovernmentNoticeItem>(`/notices/${encodeURIComponent(noticeId)}`);
}

export async function getNoticeAuditTrail(noticeId: string): Promise<NoticeAuditLogItem[]> {
  return apiRequest<NoticeAuditLogItem[]>(`/notices/${encodeURIComponent(noticeId)}/audit-trail`);
}

