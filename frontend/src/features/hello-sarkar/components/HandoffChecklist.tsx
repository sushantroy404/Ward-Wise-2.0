import React from 'react';
import { ChecklistItem } from '../types';

export interface HandoffChecklistProps {
  items: ChecklistItem[];
}

export const HandoffChecklist: React.FC<HandoffChecklistProps> = ({ items }) => {
  return (
    <section className="bg-light-surface-container border border-light-outline rounded shadow-sm p-lg flex flex-col gap-sm">
      <div className="flex items-center gap-sm">
        <span className="w-8 h-8 rounded-full bg-light-primary-container text-light-on-primary-container flex items-center justify-center shrink-0">
          <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
            account_balance
          </span>
        </span>
        <h2 className="font-title text-title-md text-light-on-surface">Handoff Checklist</h2>
      </div>

      <ul className="flex flex-col gap-xs pt-xs">
        {items.map((item) => (
          <li
            key={item.id}
            className={`flex items-center gap-xs font-body text-body-sm ${
              item.isComplete ? 'text-light-on-surface' : 'text-light-on-surface-variant'
            }`}
          >
            {item.isComplete ? (
              <span
                className="material-symbols-outlined text-[16px] text-light-primary"
                aria-hidden="true"
              >
                check_circle
              </span>
            ) : item.isExternalLink ? (
              <span
                className="material-symbols-outlined text-[16px] text-light-on-surface-variant"
                aria-hidden="true"
              >
                open_in_new
              </span>
            ) : (
              <span
                className="material-symbols-outlined text-[16px] text-light-on-surface-variant"
                aria-hidden="true"
              >
                radio_button_unchecked
              </span>
            )}
            <span>{item.label}</span>
          </li>
        ))}
      </ul>
    </section>
  );
};
