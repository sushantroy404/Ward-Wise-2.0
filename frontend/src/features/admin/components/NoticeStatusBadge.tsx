import type { NoticeDraftStatus } from '../types';

const STATUS_STYLES: Record<NoticeDraftStatus, string> = {
  drafted: 'bg-amber-100 text-amber-900 border-amber-200',
  in_review: 'bg-blue-100 text-blue-900 border-blue-200',
  approved: 'bg-emerald-100 text-emerald-900 border-emerald-200',
  rejected: 'bg-red-100 text-red-900 border-red-200',
  published: 'bg-[#1E3D33] text-white border-[#1E3D33]',
  archived: 'bg-stone-200 text-stone-700 border-stone-300',
};

const STATUS_LABELS: Record<NoticeDraftStatus, string> = {
  drafted: 'Drafted',
  in_review: 'In Review',
  approved: 'Approved',
  rejected: 'Rejected',
  published: 'Published',
  archived: 'Archived',
};

export function NoticeStatusBadge({ status }: { status: NoticeDraftStatus }) {
  const style = STATUS_STYLES[status] ?? 'bg-stone-100 text-stone-800 border-stone-200';
  const label = STATUS_LABELS[status] ?? status;
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold ${style}`}
    >
      {label}
    </span>
  );
}
