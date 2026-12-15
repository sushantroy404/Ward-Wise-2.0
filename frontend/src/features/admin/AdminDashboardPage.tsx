import { Link } from 'react-router-dom';
import { Button, Card } from '@/components/common';
import { AdminLayout } from './components/AdminLayout';

export function AdminDashboardPage() {
  return (
    <AdminLayout>
      <div className="space-y-6">
        <Card className="p-6 border border-[#E5E0D0] bg-white">
          <h1 className="text-2xl font-bold text-[#1E3D33]">Administrative Overview</h1>
          <p className="mt-2 text-sm text-[#5A6B64]">
            Manage official government notice uploads, review AI-extracted drafts, and publish
            verified notices to the citizen feed.
          </p>
          <div className="mt-5 flex flex-wrap gap-3">
            <Link to="/admin/notices">
              <Button type="button" variant="primary">
                Open Notice Queue
              </Button>
            </Link>
            <Link to="/admin/upload">
              <Button type="button" variant="secondary">
                Upload New Notice
              </Button>
            </Link>
            <Link to="/admin/history">
              <Button type="button" variant="secondary">
                Publication History
              </Button>
            </Link>
            <Link to="/admin/audit">
              <Button type="button" variant="secondary">
                Audit Activity
              </Button>
            </Link>
          </div>
        </Card>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Card className="p-4 border border-[#E5E0D0] bg-white">
            <p className="text-xs font-semibold uppercase tracking-wider text-[#5A6B64]">
              Notice Queue
            </p>
            <p className="mt-1 text-sm text-[#1E3D33]">
              Review, edit metadata, and approve or reject scanned notice drafts.
            </p>
            <Link
              to="/admin/notices"
              className="mt-3 inline-block text-xs font-semibold text-[#1E3D33] hover:underline"
            >
              Go to queue &rarr;
            </Link>
          </Card>

          <Card className="p-4 border border-[#E5E0D0] bg-white">
            <p className="text-xs font-semibold uppercase tracking-wider text-[#5A6B64]">
              Document Ingestion
            </p>
            <p className="mt-1 text-sm text-[#1E3D33]">
              Upload PDFs and images to trigger persistent background OCR jobs.
            </p>
            <Link
              to="/admin/upload"
              className="mt-3 inline-block text-xs font-semibold text-[#1E3D33] hover:underline"
            >
              Upload notice &rarr;
            </Link>
          </Card>

          <Card className="p-4 border border-[#E5E0D0] bg-white">
            <p className="text-xs font-semibold uppercase tracking-wider text-[#5A6B64]">
              Publication History
            </p>
            <p className="mt-1 text-sm text-[#1E3D33]">
              Inspect officially published municipal notices and feed post linkages.
            </p>
            <Link
              to="/admin/history"
              className="mt-3 inline-block text-xs font-semibold text-[#1E3D33] hover:underline"
            >
              View history &rarr;
            </Link>
          </Card>

          <Card className="p-4 border border-[#E5E0D0] bg-white">
            <p className="text-xs font-semibold uppercase tracking-wider text-[#5A6B64]">
              Audit Trail
            </p>
            <p className="mt-1 text-sm text-[#1E3D33]">
              Inspect immutable audit records for any notice across its lifecycle.
            </p>
            <Link
              to="/admin/audit"
              className="mt-3 inline-block text-xs font-semibold text-[#1E3D33] hover:underline"
            >
              View audit log &rarr;
            </Link>
          </Card>
        </div>
      </div>
    </AdminLayout>
  );
}
