import React from 'react';

export interface GeminiFollowUpQuestionsProps {
  questions: string[];
  onSelectQuestion: (question: string) => void;
  activeQuestion?: string | null;
}

export const GeminiFollowUpQuestions: React.FC<GeminiFollowUpQuestionsProps> = ({
  questions,
  onSelectQuestion,
  activeQuestion,
}) => {
  return (
    <div>
      <h2 className="font-label text-label-md text-light-on-surface mb-xs">
        Ask Follow-up Questions
      </h2>
      <div className="flex flex-wrap gap-xs">
        {questions.map((question, index) => {
          const isSelected = activeQuestion === question;
          return (
            <button
              key={index}
              type="button"
              onClick={() => onSelectQuestion(question)}
              className={`px-md py-xs rounded-full border text-left font-body text-body-sm transition-colors duration-state-change focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-primary ${
                isSelected
                  ? 'bg-light-primary-container text-light-on-primary-container border-light-primary font-body font-semibold'
                  : 'bg-light-surface-hover border-light-outline text-light-on-surface hover:bg-light-outline'
              }`}
            >
              {question}
            </button>
          );
        })}
      </div>
    </div>
  );
};
