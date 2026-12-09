import React from 'react';
import { KeyPointItem } from '../types';

export interface GeminiSummaryCardProps {
  summary: string;
  keyPoints: KeyPointItem[];
  subtitle?: string;
}

export const GeminiSummaryCard: React.FC<GeminiSummaryCardProps> = ({
  summary,
  keyPoints,
  subtitle = 'Synthesized from post text and photo',
}) => {
  return (
    <section className="bg-light-surface-container border border-light-outline rounded shadow-sm p-lg flex flex-col gap-md">
      <div className="flex items-center justify-between pb-sm border-b border-light-outline">
        <div className="flex items-center gap-sm">
          <span className="w-8 h-8 rounded-full bg-light-primary-container text-light-on-primary-container flex items-center justify-center shrink-0">
            <svg className="w-4 h-4 fill-current" viewBox="0 0 24 24" aria-hidden="true">
              <path d="M12 2C12.4 7.3 16.7 11.6 22 12C16.7 12.4 12.4 16.7 12 22C11.6 16.7 7.3 12.4 2 12C7.3 11.6 11.6 7.3 12 2Z"></path>
            </svg>
          </span>
          <div>
            <h2 className="font-title text-title-md text-light-on-surface">Summary &amp; Key Points</h2>
            <p className="font-body text-body-sm text-light-on-surface-variant">{subtitle}</p>
          </div>
        </div>
      </div>

      <p className="font-body text-body-md text-light-on-surface leading-relaxed">
        {summary}
      </p>

      <ul className="flex flex-col gap-xs list-disc pl-lg text-light-on-surface">
        {keyPoints.map((point, index) => (
          <li key={index} className="font-body text-body-sm">
            <strong>{point.label}:</strong> {point.value}
          </li>
        ))}
      </ul>
    </section>
  );
};
