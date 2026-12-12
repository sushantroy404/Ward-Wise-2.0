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
          </div>
        </Card>
      </div>
    </AdminLayout>
  );
}
