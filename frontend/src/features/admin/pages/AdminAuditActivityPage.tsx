import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Button, Card, Input } from '@/components/common';
import { AdminLayout } from '../components/AdminLayout';
import { NoticeStatusBadge } from '../components/NoticeStatusBadge';
import { getNoticeAuditTrail, listPublishedNotices } from '../adminApi';
import type { GovernmentNoticeItem, NoticeAuditLogItem, NoticeDraftStatus } from '../types';

export function AdminAuditActivityPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const noticeIdParam = searchParams.get('notice_id') || '';

  const [noticeIdInput, setNoticeIdInput] = useState(noticeIdParam);
  const [publishedNotices, setPublishedNotices] = useState<GovernmentNoticeItem[]>([]);
  const [auditEvents, setAuditEvents] = useState<NoticeAuditLogItem[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Load recent published notices to populate quick selector
  useEffect(() => {
    listPublishedNotices({ limit: 15 })
      .then(setPublishedNotices)
      .catch(() => {});
  }, []);

  const loadAuditTrail = async (id: string) => {
    if (!id.trim()) return;
    setIsLoading(true);
    setError(null);
    try {
      const data = await getNoticeAuditTrail(id.trim());
      setAuditEvents(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to retrieve audit trail');
      setAuditEvents([]);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    if (noticeIdParam) {
      setNoticeIdInput(noticeIdParam);
      loadAuditTrail(noticeIdParam);
    }
  }, [noticeIdParam]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (noticeIdInput.trim()) {
      setSearchParams({ notice_id: noticeIdInput.trim() });
      loadAuditTrail(noticeIdInput.trim());
    }
  };

  const handleSelectNotice = (id: string) => {
    setNoticeIdInput(id);
    setSearchParams({ notice_id: id });
    loadAuditTrail(id);
  };

  return (
    <AdminLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-[#1E3D33]">Audit Activity</h1>
          <p className="mt-1 text-sm text-[#5A6B64]">
            Inspect the immutable event timeline for any notice across its complete administrative lifecycle
            without exposing internal credentials or raw storage pathways.
          </p>
        </div>

        <Card className="p-4 border border-[#E5E0D0] bg-white space-y-4">
          <form onSubmit={handleSubmit} className="flex flex-wrap items-end gap-3">
            <div className="flex-1 min-w-[280px]">
              <label htmlFor="audit-notice-id" className="block text-xs font-semibold text-[#1E3D33]">
                Notice ID or Draft ID
              </label>
              <Input
                id="audit-notice-id"
                type="text"
                placeholder="Enter notice or draft UUID..."
                value={noticeIdInput}
                onChange={(e) => setNoticeIdInput(e.target.value)}
                className="mt-1"
              />
            </div>
            <Button type="submit" variant="primary">
              Load Audit Log
            </Button>
          </form>

          {publishedNotices.length > 0 && (
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-[#5A6B64]">
                Quick Select Recent Published Notices:
              </p>
              <div className="mt-2 flex flex-wrap gap-2">
                {publishedNotices.map((n) => (
                  <button
                    key={n.id}
                    type="button"
                    onClick={() => handleSelectNotice(n.id)}
                    className={`rounded-lg border px-2.5 py-1 text-xs font-medium transition-colors ${
                      noticeIdInput === n.id
                        ? 'border-[#1E3D33] bg-[#1E3D33] text-white'
                        : 'border-[#E5E0D0] bg-[#FAF7EE] text-[#1E3D33] hover:bg-[#1E3D33]/10'
                    }`}
                  >
                    Ward {n.ward_number}: {n.title_nepali.slice(0, 24)}...
                  </button>
                ))}
              </div>
            </div>
          )}
        </Card>

        {error && (
          <div
            role="alert"
            className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700"
          >
            {error}
          </div>
        )}

        {isLoading ? (
          <div className="rounded-xl border border-[#E5E0D0] bg-white p-8 text-center text-sm text-[#5A6B64]">
            Retrieving audit records...
          </div>
        ) : !noticeIdInput.trim() ? (
          <Card className="p-8 text-center border border-[#E5E0D0] bg-white">
            <p className="text-base font-medium text-[#1E3D33]">No Notice Selected</p>
            <p className="mt-1 text-sm text-[#5A6B64]">
              Enter a Notice or Draft ID above or select one from the quick select options to inspect its audit trail.
            </p>
          </Card>
        ) : auditEvents.length === 0 ? (
          <Card className="p-8 text-center border border-[#E5E0D0] bg-white">
            <p className="text-base font-medium text-[#1E3D33]">No Audit Events Found</p>
            <p className="mt-1 text-sm text-[#5A6B64]">
              No audit trail events have been recorded for ID: <span className="font-mono">{noticeIdInput}</span>.
            </p>
          </Card>
        ) : (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-bold uppercase tracking-wider text-[#1E3D33]">
                Audit Trail for <span className="font-mono text-xs">{noticeIdInput}</span> ({auditEvents.length} events)
              </h2>
            </div>

            <div className="overflow-hidden rounded-xl border border-[#E5E0D0] bg-white shadow-sm">
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-[#E5E0D0] text-left text-sm">
                  <thead className="bg-[#FAF7EE] text-xs font-bold uppercase tracking-wider text-[#1E3D33]">
                    <tr>
                      <th scope="col" className="px-4 py-3">Timestamp</th>
                      <th scope="col" className="px-4 py-3">Actor ID</th>
                      <th scope="col" className="px-4 py-3">Status Transition</th>
                      <th scope="col" className="px-4 py-3">Reason / Action</th>
                      <th scope="col" className="px-4 py-3">Metadata</th>
                      <th scope="col" className="px-4 py-3">Request ID</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E5E0D0]">
                    {auditEvents.map((evt) => (
                      <tr key={evt.id} className="hover:bg-[#FAF7EE]/50 transition-colors">
                        <td className="px-4 py-3.5 text-xs text-[#5A6B64] whitespace-nowrap">
                          {new Date(evt.timestamp).toLocaleString()}
                        </td>
                        <td className="px-4 py-3.5 text-xs font-mono text-[#1E3D33]">
                          {evt.actor_id}
                        </td>
                        <td className="px-4 py-3.5">
                          <div className="flex items-center gap-1.5 flex-wrap">
                            <NoticeStatusBadge status={(evt.from_status || 'drafted') as NoticeDraftStatus} />
                            <span className="text-xs text-[#82928A] font-bold">&rarr;</span>
                            <NoticeStatusBadge status={(evt.to_status || 'drafted') as NoticeDraftStatus} />
                          </div>
                        </td>
                        <td className="px-4 py-3.5 text-xs text-[#1E3D33]">
                          {evt.reason || <span className="text-[#82928A]">Routine lifecycle transition</span>}
                        </td>
                        <td className="px-4 py-3.5 text-xs text-[#5A6B64] max-w-xs truncate">
                          {evt.extra_metadata && Object.keys(evt.extra_metadata).length > 0 ? (
                            <span
                              className="font-mono text-[11px] bg-[#FAF7EE] px-1.5 py-0.5 rounded border border-[#E5E0D0]"
                              title={JSON.stringify(evt.extra_metadata, null, 2)}
                            >
                              {JSON.stringify(evt.extra_metadata)}
                            </span>
                          ) : (
                            <span className="text-[#82928A]">—</span>
                          )}
                        </td>
                        <td className="px-4 py-3.5 text-xs font-mono text-[#82928A]">
                          {evt.request_id || '—'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}
      </div>
    </AdminLayout>
  );
}
