import React from 'react';
import { AttachedEvidence } from '../types';

export interface EvidenceAttachmentCardProps {
  evidence: AttachedEvidence;
}

export const EvidenceAttachmentCard: React.FC<EvidenceAttachmentCardProps> = ({ evidence }) => {
  return (
    <div>
      <span className="font-label text-label-md text-light-on-surface block mb-xs">
        Attached Evidence from Post
      </span>
      <div className="flex items-center gap-md p-sm rounded border border-light-outline bg-light-surface-hover">
        <img
          src={evidence.imageUrl}
          alt={evidence.altText}
          className="w-20 h-14 rounded object-cover border border-light-outline shrink-0"
        />
        <div className="min-w-0">
          <p className="font-body font-semibold text-light-on-surface truncate">
            {evidence.fileName}
          </p>
          <p className="font-body text-body-sm text-light-on-surface-variant truncate">
            {evidence.sourceLabel}
          </p>
        </div>
      </div>
    </div>
  );
};
