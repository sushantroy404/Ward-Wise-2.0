import React from 'react';
import { SourcePost } from '../types';

export interface GeminiSourcePostPreviewProps {
  post: SourcePost;
  onLike?: () => void;
  onComment?: () => void;
  onShare?: () => void;
}

export const GeminiSourcePostPreview: React.FC<GeminiSourcePostPreviewProps> = ({
  post,
  onLike,
  onComment,
  onShare,
}) => {
  return (
    <article className="bg-light-surface-container border border-light-outline rounded shadow-sm overflow-hidden">
      <header className="px-lg pt-md pb-sm flex items-start justify-between gap-sm">
        <div className="flex items-center gap-sm min-w-0">
          <img
            src={post.author.avatarUrl}
            alt={post.author.name}
            className="w-10 h-10 rounded-full object-cover border border-light-outline shrink-0"
          />
          <div className="min-w-0">
            <p className="font-body text-body-md-strong text-light-on-surface truncate">
              {post.author.name}{' '}
              <span className="text-light-on-surface-variant font-body text-body-sm">in</span>{' '}
              <span className="text-light-primary font-label text-label-md">
                {post.communityName}
              </span>
            </p>
            <p className="font-body text-body-sm text-light-on-surface-variant">
              {post.timestamp} · {post.locationTag} · {post.privacy}
            </p>
          </div>
        </div>
        <button
          type="button"
          aria-label="More options"
          className="w-8 h-8 rounded-full hover:bg-light-surface-hover text-light-on-surface-variant flex items-center justify-center shrink-0 transition-colors duration-state-change"
        >
          <span className="material-symbols-outlined text-[18px]">more_horiz</span>
        </button>
      </header>

      <div className="px-lg pb-md">
        <p className="font-body text-body-md text-light-on-surface">
          {post.content}
        </p>
      </div>

      {post.mediaUrl && (
        <div className="w-full border-y border-light-outline">
          <img
            src={post.mediaUrl}
            alt={post.mediaAlt || 'Community post attachment'}
            className="w-full max-h-[340px] object-cover"
          />
        </div>
      )}

      <div className="px-lg py-sm flex items-center justify-between text-light-on-surface-variant">
        <span className="font-body text-body-sm">{post.reactionCount} reactions</span>
        <span className="font-body text-body-sm">
          {post.commentCount} comments · {post.shareCount} shares
        </span>
      </div>

      <div className="mx-lg border-t border-light-outline py-xs grid grid-cols-4 gap-xs">
        <button
          type="button"
          onClick={onLike}
          className="flex items-center justify-center gap-xs py-sm rounded text-light-on-surface-variant hover:bg-light-surface-hover font-label text-label-md transition-colors duration-state-change focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-primary"
        >
          <span className="material-symbols-outlined text-[18px]" aria-hidden="true">thumb_up</span>
          <span>Like</span>
        </button>
        <button
          type="button"
          onClick={onComment}
          className="flex items-center justify-center gap-xs py-sm rounded text-light-on-surface-variant hover:bg-light-surface-hover font-label text-label-md transition-colors duration-state-change focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-primary"
        >
          <span className="material-symbols-outlined text-[18px]" aria-hidden="true">chat_bubble_outline</span>
          <span>Comment</span>
        </button>
        <button
          type="button"
          onClick={onShare}
          className="flex items-center justify-center gap-xs py-sm rounded text-light-on-surface-variant hover:bg-light-surface-hover font-label text-label-md transition-colors duration-state-change focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-primary"
        >
          <span className="material-symbols-outlined text-[18px]" aria-hidden="true">share</span>
          <span>Share</span>
        </button>
        <button
          type="button"
          aria-current="true"
          className="flex items-center justify-center gap-xs py-sm rounded bg-light-primary-container text-light-on-primary-container font-label text-label-md"
        >
          <svg className="w-4 h-4 fill-current" viewBox="0 0 24 24" aria-hidden="true">
            <path d="M12 2C12.4 7.3 16.7 11.6 22 12C16.7 12.4 12.4 16.7 12 22C11.6 16.7 7.3 12.4 2 12C7.3 11.6 11.6 7.3 12 2Z"></path>
          </svg>
          <span>Gemini</span>
        </button>
      </div>
    </article>
  );
};
