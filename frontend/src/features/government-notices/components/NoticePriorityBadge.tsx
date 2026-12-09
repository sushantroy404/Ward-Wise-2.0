import React from 'react';
import { NoticePriority } from '../types';

interface NoticePriorityBadgeProps {
  priority: NoticePriority;
}

export const NoticePriorityBadge: React.FC<NoticePriorityBadgeProps> = ({ priority }) => {
  switch (priority) {
    case 'urgent':
      return (
        <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-label-xs font-semibold uppercase tracking-wider bg-red-100 text-crimson-red border border-red-200">
          <span className="w-1.5 h-1.5 rounded-full bg-crimson-red animate-pulse" />
          Urgent
        </span>
      );
    case 'important':
      return (
        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-label-xs font-semibold uppercase tracking-wider bg-amber-50 text-amber-800 border border-amber-200">
          <span className="w-1.5 h-1.5 rounded-full bg-amber" />
          Important
        </span>
      );
    case 'normal':
    default:
      return (
        <span className="inline-flex items-center px-2 py-0.5 rounded text-label-xs font-medium text-light-on-surface-variant bg-light-surface-container border border-light-outline">
          Normal
        </span>
      );
  }
};
