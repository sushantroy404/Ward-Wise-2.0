import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Button, Card } from '@/components/common';
import { listNoticeDrafts } from '../adminApi';
import { AdminLayout } from '../components/AdminLayout';
import { NoticeStatusBadge } from '../components/NoticeStatusBadge';
import type { NoticeDraftListItem, NoticeDraftStatus } from '../types';

const STATUS_FILTERS: Array<{ label: string; value: NoticeDraftStatus | '' }> = [
  { label: 'All', value: '' },
  { label: 'Drafted', value: 'drafted' },
  { label: 'In Review', value: 'in_review' },
  { label: 'Approved', value: 'approved' },
  { label: 'Rejected', value: 'rejected' },
  { label: 'Published', value: 'published' },
];

export function AdminNoticeQueuePage() {
  const [statusFilter, setStatusFilter] = useState<NoticeDraftStatus | ''>('');
  const [page, setPage] = useState(1);
  const [items, setItems] = useState<NoticeDraftListItem[]>([]);
  const [total, setTotal] = useState(0);
  const [pages, setPages] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadDrafts = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await listNoticeDrafts({ status: statusFilter, page, limit: 20 });
      setItems(res.items);
      setTotal(res.total);
      setPages(Math.max(1, res.pages));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load notice drafts.');
    } finally {
      setLoading(false);
    }
  }, [statusFilter, page]);

  useEffect(() => {
    void loadDrafts();
  }, [loadDrafts]);

  return (
    <AdminLayout>
      <Card className="p-6 border border-[#E5E0D0] bg-white space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-xl font-bold text-[#1E3D33]">Notice Management Queue</h1>
            <p className="text-sm text-[#5A6B64]">
              {total} {total === 1 ? 'draft' : 'drafts'} found
            </p>
          </div>
          <Link to="/admin/upload">
            <Button type="button" variant="primary" size="sm">
              Upload Notice
            </Button>
          </Link>
        </div>

        <div className="flex flex-wrap gap-2" role="group" aria-label="Filter by status">
          {STATUS_FILTERS.map((f) => (
            <button
              key={f.label}
              type="button"
              onClick={() => {
                setStatusFilter(f.value);
                setPage(1);
              }}
              className={`rounded-full px-3 py-1 text-xs font-semibold border transition-colors ${
                statusFilter === f.value
                  ? 'bg-[#1E3D33] text-white border-[#1E3D33]'
                  : 'bg-white text-[#1E3D33] border-[#E5E0D0] hover:bg-[#FCFAF2]'
              }`}
            >
              {f.label}
            </button>
          ))}
        </div>

        {loading ? (
          <p className="py-8 text-center text-sm text-[#5A6B64]">Loading notice drafts...</p>
        ) : error ? (
          <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-800">
            {error}
          </div>
        ) : items.length === 0 ? (
          <div className="rounded-lg border border-dashed border-[#E5E0D0] p-8 text-center">
            <p className="text-sm font-medium text-[#1E3D33]">No notice drafts found</p>
            <p className="mt-1 text-xs text-[#5A6B64]">
              Upload a notice document or clear the status filter.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-[#E5E0D0] text-xs uppercase text-[#5A6B64]">
                  <th className="py-2 pr-4">Title</th>
                  <th className="py-2 pr-4">Issuer</th>
                  <th className="py-2 pr-4">Ward</th>
                  <th className="py-2 pr-4">Category</th>
                  <th className="py-2 pr-4">Status</th>
                  <th className="py-2 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E5E0D0]">
                {items.map((draft) => (
                  <tr key={draft.id} className="hover:bg-[#FCFAF2]">
                    <td className="py-3 pr-4 font-medium text-[#1E3D33]">
                      <div>{draft.title_english || draft.title_nepali}</div>
                      {draft.title_english && (
                        <div className="text-xs text-[#5A6B64]">{draft.title_nepali}</div>
                      )}
                    </td>
                    <td className="py-3 pr-4 text-[#5A6B64]">{draft.issuer}</td>
                    <td className="py-3 pr-4 text-[#5A6B64]">
                      {draft.ward_number !== null ? `Ward ${draft.ward_number}` : 'All'}
                    </td>
                    <td className="py-3 pr-4 text-[#5A6B64]">{draft.category}</td>
                    <td className="py-3 pr-4">
                      <NoticeStatusBadge status={draft.status} />
                    </td>
                    <td className="py-3 text-right">
                      <Link
                        to={`/admin/notices/${draft.id}`}
                        className="text-sm font-semibold text-[#1E3D33] hover:underline"
                      >
                        Review
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {pages > 1 && (
          <div className="flex items-center justify-between border-t border-[#E5E0D0] pt-4 text-sm">
            <span className="text-[#5A6B64]">
              Page {page} of {pages}
            </span>
            <div className="flex gap-2">
              <Button
                type="button"
                variant="secondary"
                size="sm"
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
              >
                Previous
              </Button>
              <Button
                type="button"
                variant="secondary"
                size="sm"
                disabled={page >= pages}
                onClick={() => setPage((p) => Math.min(pages, p + 1))}
              >
                Next
              </Button>
            </div>
          </div>
        )}
      </Card>
    </AdminLayout>
  );
}
