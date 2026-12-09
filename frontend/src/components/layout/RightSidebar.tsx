import type { ReactNode } from 'react';
import { cn } from '@/lib/cn';

export interface RightSidebarProps {
  children: ReactNode;
  ariaLabel?: string;
  className?: string;
}

export function RightSidebar({
  children,
  ariaLabel = 'Right sidebar',
  className,
}: RightSidebarProps) {
  return (
    <aside
      aria-label={ariaLabel}
      className={cn(
        'hidden md:flex flex-col gap-md w-[312px] xl:w-[336px] shrink-0 sticky top-[68px] max-h-[calc(100vh-80px)] overflow-y-auto subtle-scrollbar',
        className,
      )}
    >
      {children}
    </aside>
  );
}
