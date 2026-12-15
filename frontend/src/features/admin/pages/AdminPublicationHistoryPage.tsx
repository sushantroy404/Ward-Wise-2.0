import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Button, Card, Input } from '@/components/common';
import { AdminLayout } from '../components/AdminLayout';
import { NoticeStatusBadge } from '../components/NoticeStatusBadge';
import { getPublishedNotice, listPublishedNotices } from '../adminApi';
import type { GovernmentNoticeItem, NoticeDraftStatus } from '../types';

export function AdminPublicationHistoryPage() {
  const [notices, setNotices] = useState<GovernmentNoticeItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [wardFilter, setWardFilter] = useState('');
  const [authorityFilter, setAuthorityFilter] = useState('');

  const loadNotices = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const parsedWard = wardFilter.trim() ? Number(wardFilter) : undefined;
      const data = await listPublishedNotices({
        ward_number: Number.isFinite(parsedWard) ? parsedWard : undefined,
        authority: authorityFilter.trim() || undefined,
      });
      // Enrich with individual details to retrieve publisher, published_at, and canonical_post_id
      const enriched = await Promise.all(
        data.map(async (item) => {
          if (item.published_by_user_id && item.published_at) {
            return item;
          }
          try {
            const detail = await getPublishedNotice(item.id);
            return { ...item, ...detail };
          } catch {
            return item;
          }
        }),
      );
      setNotices(enriched);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load publication history');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadNotices();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleFilterSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    loadNotices();
  };

  return (
    <AdminLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-[#1E3D33]">Publication History</h1>
            <p className="mt-1 text-sm text-[#5A6B64]">
              View all officially published municipal notices, associated civic feed synchronizations,
              and full audit trails.
            </p>
          </div>
          <Button type="button" variant="secondary" onClick={loadNotices}>
            Refresh
          </Button>
        </div>

        <Card className="p-4 border border-[#E5E0D0] bg-white">
          <form onSubmit={handleFilterSubmit} className="flex flex-wrap items-end gap-3">
            <div className="w-36">
              <label htmlFor="pub-ward" className="block text-xs font-semibold text-[#1E3D33]">
                Ward Number
              </label>
              <Input
                id="pub-ward"
                type="number"
                placeholder="e.g. 3"
                value={wardFilter}
                onChange={(e) => setWardFilter(e.target.value)}
                className="mt-1"
              />
            </div>
            <div className="flex-1 min-w-[200px]">
              <label htmlFor="pub-auth" className="block text-xs font-semibold text-[#1E3D33]">
                Issuer / Authority
              </label>
              <Input
                id="pub-auth"
                type="text"
                placeholder="Search authority / issuer..."
                value={authorityFilter}
                onChange={(e) => setAuthorityFilter(e.target.value)}
                className="mt-1"
              />
            </div>
            <Button type="submit" variant="primary">
              Filter
            </Button>
            {(wardFilter || authorityFilter) && (
              <Button
                type="button"
                variant="secondary"
                onClick={() => {
                  setWardFilter('');
                  setAuthorityFilter('');
                  listPublishedNotices().then(setNotices).catch(() => {});
                }}
              >
                Clear
              </Button>
            )}
          </form>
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
            Loading publication history...
          </div>
        ) : notices.length === 0 ? (
          <Card className="p-8 text-center border border-[#E5E0D0] bg-white">
            <p className="text-base font-medium text-[#1E3D33]">No published notices found</p>
            <p className="mt-1 text-sm text-[#5A6B64]">
              Notices appear here immediately after approval and official publication.
            </p>
            <div className="mt-4">
              <Link to="/admin/notices">
                <Button type="button" variant="primary">
                  Go to Notice Queue
                </Button>
              </Link>
            </div>
          </Card>
        ) : (
          <div className="overflow-hidden rounded-xl border border-[#E5E0D0] bg-white shadow-sm">
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-[#E5E0D0] text-left text-sm">
                <thead className="bg-[#FAF7EE] text-xs font-bold uppercase tracking-wider text-[#1E3D33]">
                  <tr>
                    <th scope="col" className="px-4 py-3">Notice Title</th>
                    <th scope="col" className="px-4 py-3">Ward</th>
                    <th scope="col" className="px-4 py-3">Issuer</th>
                    <th scope="col" className="px-4 py-3">Status</th>
                    <th scope="col" className="px-4 py-3">Publisher ID</th>
                    <th scope="col" className="px-4 py-3">Published At</th>
                    <th scope="col" className="px-4 py-3">Canonical Feed Post</th>
                    <th scope="col" className="px-4 py-3">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E5E0D0]">
                  {notices.map((item) => (
                    <tr key={item.id} className="hover:bg-[#FAF7EE]/50 transition-colors">
                      <td className="px-4 py-3.5">
                        <div className="font-semibold text-[#1E3D33]">{item.title_nepali}</div>
                        {item.title_english && (
                          <div className="text-xs text-[#5A6B64]">{item.title_english}</div>
                        )}
                        <div className="mt-0.5 text-[11px] font-mono text-[#82928A]">ID: {item.id}</div>
                      </td>
                      <td className="px-4 py-3.5 text-[#1E3D33] font-medium">
                        Ward {item.ward_number ?? 'All'}
                      </td>
                      <td className="px-4 py-3.5 text-[#5A6B64]">{item.issuer}</td>
                      <td className="px-4 py-3.5">
                        <NoticeStatusBadge status={item.status as NoticeDraftStatus} />
                      </td>
                      <td className="px-4 py-3.5 text-xs font-mono text-[#5A6B64]">
                        {item.published_by_user_id || '—'}
                      </td>
                      <td className="px-4 py-3.5 text-xs text-[#5A6B64]">
                        <div>
                          {item.published_at
                            ? new Date(item.published_at).toLocaleString()
                            : item.created_at
                              ? new Date(item.created_at).toLocaleString()
                              : '—'}
                        </div>
                        {item.published_date_bs && (
                          <div className="text-[11px] text-[#82928A]">BS: {item.published_date_bs}</div>
                        )}
                      </td>
                      <td className="px-4 py-3.5">
                        {item.canonical_post_id ? (
                          <span className="inline-flex items-center rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-medium text-emerald-800 border border-emerald-200">
                            Post: {item.canonical_post_id.slice(0, 8)}...
                          </span>
                        ) : (
                          <span className="text-xs text-[#82928A]">None</span>
                        )}
                      </td>
                      <td className="px-4 py-3.5 whitespace-nowrap space-x-2">
                        <Link
                          to={`/admin/audit?notice_id=${encodeURIComponent(item.id)}`}
                          className="inline-block rounded-md border border-[#1E3D33] px-2.5 py-1 text-xs font-medium text-[#1E3D33] hover:bg-[#1E3D33] hover:text-white transition-colors"
                        >
                          Audit Trail
                        </Link>
                        <Link
                          to={`/notices/${encodeURIComponent(item.id)}`}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-block rounded-md border border-[#E5E0D0] bg-[#FAF7EE] px-2.5 py-1 text-xs font-medium text-[#1E3D33] hover:bg-[#1E3D33]/10 transition-colors"
                        >
                          Citizen View
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </AdminLayout>
  );
}
