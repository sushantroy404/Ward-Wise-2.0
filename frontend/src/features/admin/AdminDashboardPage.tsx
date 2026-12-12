import { Button, Card } from '@/components/common';
import { useAuth } from '@/features/auth';

export function AdminDashboardPage() {
  const { user, logout } = useAuth();

  return (
    <div className="bg-[#FCFAF2] min-h-[60vh] space-y-6">
      <Card className="p-6 border border-[#E5E0D0] bg-white">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-[#1E3D33]/75">
              WardWise Admin Portal
            </p>
            <h1 className="mt-1 text-2xl font-bold text-[#1E3D33]">
              Administrative Overview
            </h1>
            <p className="mt-1 text-sm text-[#5A6B64]">
              Signed in as <span className="font-semibold text-[#1E3D33]">{user?.full_name}</span>{' '}
              ({user?.role})
            </p>
          </div>
          <Button
            type="button"
            variant="secondary"
            onClick={logout}
          >
            Sign out
          </Button>
        </div>
      </Card>
    </div>
  );
}
