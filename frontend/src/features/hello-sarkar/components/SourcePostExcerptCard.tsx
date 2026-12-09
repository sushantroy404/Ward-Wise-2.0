import React from 'react';
import { SourcePostSummary } from '../types';

export interface SourcePostExcerptCardProps {
  post: SourcePostSummary;
}

export const SourcePostExcerptCard: React.FC<SourcePostExcerptCardProps> = ({ post }) => {
  return (
    <section className="bg-light-surface-container border border-light-outline rounded shadow-sm p-lg flex flex-col gap-sm">
      <h2 className="font-label text-label-md text-light-on-surface-variant uppercase tracking-wider">
        Source Post
      </h2>

      <div className="flex items-center gap-sm">
        <img
          src={post.authorAvatarUrl}
          alt={post.authorName}
          className="w-8 h-8 rounded-full object-cover border border-light-outline shrink-0"
        />
        <div className="min-w-0">
          <p className="font-body font-semibold text-light-on-surface truncate">
            {post.authorName}
          </p>
          <p className="font-label text-label-xs text-light-on-surface-variant truncate">
            {post.communityName} · {post.timestamp}
          </p>
        </div>
      </div>

      <p className="font-body text-body-sm text-light-on-surface-variant line-clamp-3">
        {post.content}
      </p>
    </section>
  );
};
