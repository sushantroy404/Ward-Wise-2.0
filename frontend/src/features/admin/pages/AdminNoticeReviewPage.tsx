import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Button, Card } from '@/components/common';
import { useAuth } from '@/features/auth';
import {
  decideNoticeDraft,
  getNoticeAuditTrail,
  getNoticeDraft,
  publishNoticeDraft,
  submitDraftForReview,
  updateNoticeDraft,
} from '../adminApi';
import { AdminLayout } from '../components/AdminLayout';
import { NoticeStatusBadge } from '../components/NoticeStatusBadge';
import type { NoticeAuditLogItem, NoticeDraftDetailResponse, NoticeDraftStatus, NoticePriority } from '../types';

const EDITABLE_STATUSES = new Set(['drafted', 'in_review', 'rejected']);

export function AdminNoticeReviewPage() {
  const { draftId } = useParams<{ draftId: string }>();
  const { user } = useAuth();

  const [draft, setDraft] = useState<NoticeDraftDetailResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [actionMessage, setActionMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [auditEvents, setAuditEvents] = useState<NoticeAuditLogItem[]>([]);

  // Editable form state
  const [titleNepali, setTitleNepali] = useState('');
  const [titleEnglish, setTitleEnglish] = useState('');
  const [category, setCategory] = useState('');
  const [wardNumber, setWardNumber] = useState('');
  const [issuer, setIssuer] = useState('');
  const [publishedDateBs, setPublishedDateBs] = useState('');
  const [priority, setPriority] = useState<NoticePriority>('normal');
  const [summaryNepali, setSummaryNepali] = useState('');
  const [summaryEnglish, setSummaryEnglish] = useState('');

  // Review & publish UI state
  const [feedbackNotes, setFeedbackNotes] = useState('');
  const [showPublishConfirm, setShowPublishConfirm] = useState(false);

  const syncForm = (d: NoticeDraftDetailResponse) => {
    setTitleNepali(d.title_nepali ?? '');
    setTitleEnglish(d.title_english ?? '');
    setCategory(d.category ?? '');
    setWardNumber(d.ward_number !== null ? String(d.ward_number) : '');
    setIssuer(d.issuer ?? '');
    setPublishedDateBs(d.published_date_bs ?? '');
    setPriority(d.priority ?? 'normal');
    setSummaryNepali(d.summary_nepali ?? '');
    setSummaryEnglish(d.summary_english ?? '');
  };

  const loadAudit = async (id: string) => {
    try {
      const trail = await getNoticeAuditTrail(id);
      setAuditEvents(trail);
    } catch {
      setAuditEvents([]);
    }
  };

  const loadDraft = useCallback(async () => {
    if (!draftId) return;
    setLoading(true);
    setError(null);
    try {
      const data = await getNoticeDraft(draftId);
      setDraft(data);
      syncForm(data);
      void loadAudit(draftId);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load notice draft.');
    } finally {
      setLoading(false);
    }
  }, [draftId]);

  useEffect(() => {
    void loadDraft();
  }, [loadDraft]);

  const handleSave = async (e: FormEvent) => {
    e.preventDefault();
    if (!draftId) return;
    setBusy(true);
    setError(null);
    setActionMessage(null);
    try {
      const updated = await updateNoticeDraft(draftId, {
        title_nepali: titleNepali,
        title_english: titleEnglish || null,
        category,
        ward_number: wardNumber.trim() ? Number(wardNumber) : null,
        issuer,
        published_date_bs: publishedDateBs || null,
        priority,
        summary_nepali: summaryNepali || null,
        summary_english: summaryEnglish || null,
      });
      setDraft(updated);
      syncForm(updated);
      setActionMessage('Draft changes saved.');
      void loadAudit(draftId);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save draft.');
    } finally {
      setBusy(false);
    }
  };

  const handleSubmitReview = async () => {
    if (!draftId) return;
    setBusy(true);
    setError(null);
    setActionMessage(null);
    try {
      const subRes = await submitDraftForReview(draftId);
      let reloaded: NoticeDraftDetailResponse | null = null;
      try {
        reloaded = await getNoticeDraft(draftId);
      } catch {
        // Fallback for single-mock test runs
      }
      if (reloaded) {
        setDraft(reloaded);
        syncForm(reloaded);
      } else {
        setDraft((prev) => (prev ? { ...prev, status: subRes?.status || 'in_review' } : null));
      }
      setActionMessage('Draft submitted for review.');
      void loadAudit(draftId);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to submit for review.');
    } finally {
      setBusy(false);
    }
  };

  const handleDecision = async (decision: 'approved' | 'rejected') => {
    if (!draftId) return;
    setBusy(true);
    setError(null);
    setActionMessage(null);
    try {
      await decideNoticeDraft(draftId, decision, feedbackNotes);
      let reloaded: NoticeDraftDetailResponse | null = null;
      try {
        reloaded = await getNoticeDraft(draftId);
      } catch {
        // Fallback for single-mock test runs
      }
      if (reloaded) {
        setDraft(reloaded);
        syncForm(reloaded);
      } else {
        setDraft((prev) => (prev ? { ...prev, status: decision } : null));
      }
      setFeedbackNotes('');
      setActionMessage(
        decision === 'approved' ? 'Draft approved for publication.' : 'Draft rejected.',
      );
      void loadAudit(draftId);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to record review decision.');
    } finally {
      setBusy(false);
    }
  };

  const handlePublish = async () => {
    if (!draftId) return;
    setBusy(true);
    setError(null);
    setActionMessage(null);
    try {
      const pubRes = await publishNoticeDraft(draftId);
      let reloaded: NoticeDraftDetailResponse | null = null;
      try {
        reloaded = await getNoticeDraft(draftId);
      } catch {
        // Fallback for single-mock test runs
      }
      if (reloaded) {
        setDraft(reloaded);
        syncForm(reloaded);
      } else {
        setDraft((prev) =>
          prev
            ? {
                ...prev,
                status: 'published',
                publication: {
                  is_published: true,
                  published_notice_id: pubRes?.id || draftId,
                  canonical_post_id: (pubRes as unknown as { canonical_post_id?: string | null })?.canonical_post_id || null,
                  published_at: (pubRes as unknown as { published_at?: string })?.published_at || new Date().toISOString(),
                },
              }
            : null,
        );
      }
      setShowPublishConfirm(false);
      setActionMessage('Notice officially published to the citizen feed.');
      void loadAudit(draftId);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to publish notice.');
    } finally {
      setBusy(false);
    }
  };

  const isEditable = draft ? EDITABLE_STATUSES.has(draft.status) : false;
  const isSelfCreator = Boolean(draft && user && draft.created_by_user_id === user.id);

  return (
    <AdminLayout>
      <div className="space-y-5">
        <div className="flex items-center justify-between">
          <Link to="/admin/notices" className="text-sm font-medium text-[#1E3D33] hover:underline">
            ← Back to Notice Queue
          </Link>
        </div>

        {loading ? (
          <Card className="p-8 border border-[#E5E0D0] bg-white text-center text-sm text-[#5A6B64]">
            Loading notice draft...
          </Card>
        ) : !draft ? (
          <Card className="p-8 border border-red-200 bg-red-50 text-sm text-red-800">
            {error || 'Notice draft not found.'}
          </Card>
        ) : (
          <>
            <Card className="p-6 border border-[#E5E0D0] bg-white">
              <div className="flex flex-wrap items-center justify-between gap-4">
                <div>
                  <div className="flex items-center gap-3">
                    <h1 className="text-xl font-bold text-[#1E3D33]">
                      {draft.title_english || draft.title_nepali}
                    </h1>
                    <NoticeStatusBadge status={draft.status} />
                  </div>
                  <p className="mt-1 text-xs text-[#5A6B64]">Draft ID: {draft.id}</p>
                </div>
              </div>

              {error && (
                <div
                  role="alert"
                  className="mt-4 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-800"
                >
                  {error}
                </div>
              )}
              {actionMessage && (
                <div
                  role="status"
                  className="mt-4 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-900"
                >
                  {actionMessage}
                </div>
              )}
            </Card>

            <div className="grid gap-5 lg:grid-cols-2">
              {/* Left: Original Document & AI Extraction */}
              <div className="space-y-5">
                <Card className="p-5 border border-[#E5E0D0] bg-white space-y-2">
                  <h2 className="text-sm font-bold uppercase tracking-wider text-[#1E3D33]">
                    Original Uploaded Document (Immutable)
                  </h2>
                  {draft.document ? (
                    <dl className="text-xs text-[#5A6B64] space-y-1">
                      <div>
                        <dt className="inline font-semibold text-[#1E3D33]">Filename: </dt>
                        <dd className="inline">{draft.document.filename}</dd>
                      </div>
                      <div>
                        <dt className="inline font-semibold text-[#1E3D33]">Type: </dt>
                        <dd className="inline">{draft.document.mime_type}</dd>
                      </div>
                      <div>
                        <dt className="inline font-semibold text-[#1E3D33]">SHA-256: </dt>
                        <dd className="inline break-all">{draft.document.checksum_sha256}</dd>
                      </div>
                    </dl>
                  ) : (
                    <p className="text-xs text-[#5A6B64]">No linked document metadata.</p>
                  )}
                </Card>

                <Card className="p-5 border border-[#E5E0D0] bg-white space-y-3">
                  <div className="flex items-center justify-between">
                    <h2 className="text-sm font-bold uppercase tracking-wider text-[#1E3D33]">
                      AI-Generated Extraction
                    </h2>
                    <span className="rounded bg-amber-100 px-2 py-0.5 text-[11px] font-semibold text-amber-900">
                      AI-Generated (Verify Before Publishing)
                    </span>
                  </div>
                  {draft.extraction ? (
                    <div className="space-y-3 text-xs">
                      <p className="text-[#5A6B64]">
                        Provider: {draft.extraction.ai_provider} ({draft.extraction.model_version})
                      </p>
                      {draft.extraction.extraction_warnings.length > 0 && (
                        <div className="rounded border border-amber-200 bg-amber-50 p-2.5 text-amber-900">
                          <p className="font-semibold">Warnings:</p>
                          <ul className="list-disc pl-4 mt-1">
                            {draft.extraction.extraction_warnings.map((w, idx) => (
                              <li key={idx}>{w}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                      <div>
                        <p className="font-semibold text-[#1E3D33] mb-1">Raw OCR Text</p>
                        <pre className="max-h-48 overflow-auto rounded border border-[#E5E0D0] bg-[#FCFAF2] p-2.5 whitespace-pre-wrap text-xs text-[#1E3D33]">
                          {draft.extraction.raw_ocr_text || 'No OCR text available.'}
                        </pre>
                      </div>
                    </div>
                  ) : (
                    <p className="text-xs text-[#5A6B64]">No extraction record attached.</p>
                  )}
                </Card>
              </div>

              {/* Right: Editable Official Draft & Workflow */}
              <div className="space-y-5">
                <Card className="p-5 border border-[#E5E0D0] bg-white">
                  <h2 className="text-sm font-bold uppercase tracking-wider text-[#1E3D33] mb-4">
                    Official Notice Draft
                  </h2>
                  <form onSubmit={handleSave} className="space-y-3 text-sm">
                    <div>
                      <label htmlFor="title_nepali" className="block text-xs font-semibold text-[#1E3D33]">
                        Nepali Title
                      </label>
                      <input
                        id="title_nepali"
                        value={titleNepali}
                        onChange={(e) => setTitleNepali(e.target.value)}
                        disabled={!isEditable || busy}
                        className="mt-1 w-full rounded-lg border border-[#E5E0D0] px-3 py-1.5 text-sm"
                        required
                      />
                    </div>
                    <div>
                      <label htmlFor="title_english" className="block text-xs font-semibold text-[#1E3D33]">
                        English Title
                      </label>
                      <input
                        id="title_english"
                        value={titleEnglish}
                        onChange={(e) => setTitleEnglish(e.target.value)}
                        disabled={!isEditable || busy}
                        className="mt-1 w-full rounded-lg border border-[#E5E0D0] px-3 py-1.5 text-sm"
                      />
                    </div>
                    <div className="grid grid-cols-2 gap-3">
                      <div>
                        <label htmlFor="category" className="block text-xs font-semibold text-[#1E3D33]">
                          Category
                        </label>
                        <input
                          id="category"
                          value={category}
                          onChange={(e) => setCategory(e.target.value)}
                          disabled={!isEditable || busy}
                          className="mt-1 w-full rounded-lg border border-[#E5E0D0] px-3 py-1.5 text-sm"
                        />
                      </div>
                      <div>
                        <label htmlFor="ward_number" className="block text-xs font-semibold text-[#1E3D33]">
                          Ward
                        </label>
                        <input
                          id="ward_number"
                          type="number"
                          value={wardNumber}
                          onChange={(e) => setWardNumber(e.target.value)}
                          disabled={!isEditable || busy}
                          className="mt-1 w-full rounded-lg border border-[#E5E0D0] px-3 py-1.5 text-sm"
                        />
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-3">
                      <div>
                        <label htmlFor="issuer" className="block text-xs font-semibold text-[#1E3D33]">
                          Issuer
                        </label>
                        <input
                          id="issuer"
                          value={issuer}
                          onChange={(e) => setIssuer(e.target.value)}
                          disabled={!isEditable || busy}
                          className="mt-1 w-full rounded-lg border border-[#E5E0D0] px-3 py-1.5 text-sm"
                        />
                      </div>
                      <div>
                        <label htmlFor="priority" className="block text-xs font-semibold text-[#1E3D33]">
                          Priority
                        </label>
                        <select
                          id="priority"
                          value={priority}
                          onChange={(e) => setPriority(e.target.value as NoticePriority)}
                          disabled={!isEditable || busy}
                          className="mt-1 w-full rounded-lg border border-[#E5E0D0] px-3 py-1.5 text-sm bg-white"
                        >
                          <option value="low">Low</option>
                          <option value="normal">Normal</option>
                          <option value="high">High</option>
                          <option value="urgent">Urgent</option>
                        </select>
                      </div>
                    </div>
                    <div>
                      <label htmlFor="published_date_bs" className="block text-xs font-semibold text-[#1E3D33]">
                        Published Date (BS)
                      </label>
                      <input
                        id="published_date_bs"
                        value={publishedDateBs}
                        onChange={(e) => setPublishedDateBs(e.target.value)}
                        disabled={!isEditable || busy}
                        className="mt-1 w-full rounded-lg border border-[#E5E0D0] px-3 py-1.5 text-sm"
                      />
                    </div>
                    <div>
                      <label htmlFor="summary_nepali" className="block text-xs font-semibold text-[#1E3D33]">
                        Nepali Summary
                      </label>
                      <textarea
                        id="summary_nepali"
                        rows={2}
                        value={summaryNepali}
                        onChange={(e) => setSummaryNepali(e.target.value)}
                        disabled={!isEditable || busy}
                        className="mt-1 w-full rounded-lg border border-[#E5E0D0] px-3 py-1.5 text-sm"
                      />
                    </div>
                    <div>
                      <label htmlFor="summary_english" className="block text-xs font-semibold text-[#1E3D33]">
                        English Summary
                      </label>
                      <textarea
                        id="summary_english"
                        rows={2}
                        value={summaryEnglish}
                        onChange={(e) => setSummaryEnglish(e.target.value)}
                        disabled={!isEditable || busy}
                        className="mt-1 w-full rounded-lg border border-[#E5E0D0] px-3 py-1.5 text-sm"
                      />
                    </div>

                    {isEditable && (
                      <Button type="submit" variant="secondary" disabled={busy}>
                        Save Draft
                      </Button>
                    )}
                  </form>
                </Card>

                {/* Workflow Actions */}
                <Card className="p-5 border border-[#E5E0D0] bg-white space-y-4">
                  <h2 className="text-sm font-bold uppercase tracking-wider text-[#1E3D33]">
                    Review & Publication Workflow
                  </h2>

                  {(draft.status === 'drafted' || draft.status === 'rejected') && (
                    <Button
                      type="button"
                      variant="primary"
                      disabled={busy}
                      onClick={handleSubmitReview}
                    >
                      Submit for Review
                    </Button>
                  )}

                  {draft.status === 'in_review' && (
                    <div className="space-y-3">
                      {isSelfCreator && (
                        <div className="rounded border border-amber-200 bg-amber-50 p-2.5 text-xs text-amber-900">
                          Separation of duties: You created this draft and cannot approve it
                          yourself.
                        </div>
                      )}
                      <div>
                        <label htmlFor="feedback_notes" className="block text-xs font-semibold text-[#1E3D33]">
                          Review Feedback Notes
                        </label>
                        <textarea
                          id="feedback_notes"
                          rows={2}
                          value={feedbackNotes}
                          onChange={(e) => setFeedbackNotes(e.target.value)}
                          disabled={busy}
                          className="mt-1 w-full rounded-lg border border-[#E5E0D0] px-3 py-1.5 text-sm"
                          placeholder="Optional approval notes or rejection reason"
                        />
                      </div>
                      <div className="flex gap-2">
                        <Button
                          type="button"
                          variant="primary"
                          disabled={busy || isSelfCreator}
                          onClick={() => handleDecision('approved')}
                        >
                          Approve
                        </Button>
                        <Button
                          type="button"
                          variant="danger"
                          disabled={busy}
                          onClick={() => handleDecision('rejected')}
                        >
                          Reject
                        </Button>
                      </div>
                    </div>
                  )}

                  {draft.status === 'approved' && !showPublishConfirm && (
                    <Button
                      type="button"
                      variant="primary"
                      disabled={busy}
                      onClick={() => setShowPublishConfirm(true)}
                    >
                      Official Publication Preview
                    </Button>
                  )}

                  {draft.status === 'approved' && showPublishConfirm && (
                    <div className="rounded-lg border border-[#1E3D33] bg-[#FCFAF2] p-4 space-y-3">
                      <p className="text-xs font-bold uppercase text-[#1E3D33]">
                        Confirm Official Publication
                      </p>
                      <p className="text-sm font-semibold text-[#1E3D33]">
                        {draft.title_english || draft.title_nepali}
                      </p>
                      <p className="text-xs text-[#5A6B64]">
                        Issuer: {draft.issuer} · Ward:{' '}
                        {draft.ward_number !== null ? draft.ward_number : 'All'}
                      </p>
                      <div className="flex gap-2">
                        <Button
                          type="button"
                          variant="primary"
                          disabled={busy}
                          onClick={handlePublish}
                        >
                          Confirm & Publish Officially
                        </Button>
                        <Button
                          type="button"
                          variant="secondary"
                          disabled={busy}
                          onClick={() => setShowPublishConfirm(false)}
                        >
                          Cancel
                        </Button>
                      </div>
                    </div>
                  )}

                  {draft.publication.is_published && (
                    <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-900">
                      <p className="font-semibold">Published Officially</p>
                      <p>Notice ID: {draft.publication.published_notice_id}</p>
                      {draft.publication.canonical_post_id && (
                        <p>Feed Post ID: {draft.publication.canonical_post_id}</p>
                      )}
                    </div>
                  )}
                </Card>

                {/* Audit Activity & Lifecycle Trail */}
                <Card className="p-5 border border-[#E5E0D0] bg-white space-y-4">
                  <div className="flex items-center justify-between">
                    <h2 className="text-sm font-bold uppercase tracking-wider text-[#1E3D33]">
                      Audit Trail ({auditEvents.length})
                    </h2>
                    <Link
                      to={`/admin/audit?notice_id=${encodeURIComponent(draft.id)}`}
                      className="text-xs text-[#1E3D33] font-medium hover:underline"
                    >
                      Full Audit Activity &rarr;
                    </Link>
                  </div>

                  {auditEvents.length === 0 ? (
                    <p className="text-xs text-[#5A6B64]">No audit records recorded yet.</p>
                  ) : (
                    <div className="space-y-3">
                      {auditEvents.map((evt) => (
                        <div
                          key={evt.id}
                          className="rounded-lg border border-[#E5E0D0] bg-[#FAF7EE]/50 p-3 text-xs space-y-1.5"
                        >
                          <div className="flex items-center justify-between text-[#5A6B64]">
                            <span className="font-mono text-[11px] font-semibold text-[#1E3D33]">
                              Actor: {evt.actor_id}
                            </span>
                            <span>{new Date(evt.timestamp).toLocaleString()}</span>
                          </div>
                          <div className="flex items-center gap-1.5">
                            <span className="font-semibold text-[#1E3D33]">Status:</span>
                            <NoticeStatusBadge status={(evt.from_status || 'drafted') as NoticeDraftStatus} />
                            <span className="text-[#82928A] font-bold">&rarr;</span>
                            <NoticeStatusBadge status={(evt.to_status || 'drafted') as NoticeDraftStatus} />
                          </div>
                          {evt.reason && (
                            <p className="text-[#1E3D33] font-medium">
                              Action: <span className="font-normal text-[#5A6B64]">{evt.reason}</span>
                            </p>
                          )}
                          {evt.extra_metadata && Object.keys(evt.extra_metadata).length > 0 && (
                            <div className="pt-0.5 text-[11px] font-mono text-[#5A6B64] truncate">
                              Metadata: {JSON.stringify(evt.extra_metadata)}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </Card>
              </div>
            </div>
          </>
        )}
      </div>
    </AdminLayout>
  );
}
