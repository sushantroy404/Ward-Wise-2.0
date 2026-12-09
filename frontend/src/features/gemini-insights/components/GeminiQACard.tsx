import React, { useState, useRef } from 'react';
import { GeminiFollowUpQuestions } from './GeminiFollowUpQuestions';
import { QAPair } from '../types';

export interface GeminiQACardProps {
  suggestedQuestions: string[];
  mockAnswers: Record<string, string>;
}

export const GeminiQACard: React.FC<GeminiQACardProps> = ({
  suggestedQuestions,
  mockAnswers,
}) => {
  const [qaThread, setQaThread] = useState<QAPair[]>([]);
  const [inputText, setInputText] = useState<string>('');
  const [activeQuestion, setActiveQuestion] = useState<string | null>(null);
  const idCounterRef = useRef<number>(0);

  const handleAskQuestion = (question: string) => {
    const trimmed = question.trim();
    if (!trimmed) return;

    setActiveQuestion(trimmed);

    // Fallback answer for arbitrary questions
    const answer =
      mockAnswers[trimmed] ||
      `Based on the post context, local commuters are advised to allow extra travel time. (Demo response for "${trimmed}")`;

    idCounterRef.current += 1;
    const newPair: QAPair = {
      id: `qa-${Date.now()}-${idCounterRef.current}`,
      question: trimmed,
      answer,
    };

    setQaThread((prev) => [...prev, newPair]);
    setInputText('');
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    handleAskQuestion(inputText);
  };

  const handleClearThread = () => {
    setQaThread([]);
    setActiveQuestion(null);
  };

  return (
    <section className="bg-light-surface-container border border-light-outline rounded shadow-sm p-lg flex flex-col gap-md">
      <GeminiFollowUpQuestions
        questions={suggestedQuestions}
        onSelectQuestion={handleAskQuestion}
        activeQuestion={activeQuestion}
      />

      {qaThread.length > 0 && (
        <div className="flex flex-col gap-sm p-md rounded bg-light-surface-hover border border-light-outline">
          <div className="flex items-center justify-between pb-xs border-b border-light-outline/60">
            <span className="font-label text-label-xs text-light-on-surface-variant uppercase tracking-wider">
              Demonstration Q&amp;A Thread
            </span>
            <button
              type="button"
              onClick={handleClearThread}
              className="font-label text-label-xs text-light-primary hover:underline"
            >
              Clear thread
            </button>
          </div>

          <div className="flex flex-col gap-md max-h-[300px] overflow-y-auto pr-xs">
            {qaThread.map((item) => (
              <div key={item.id} className="flex flex-col gap-xs text-body-sm">
                <p className="font-body text-body-sm text-light-on-surface">
                  <strong className="font-body font-semibold text-light-primary">You:</strong> {item.question}
                </p>
                <div className="p-sm rounded bg-light-surface-container border border-light-outline/80">
                  <p className="font-body text-body-sm text-light-on-surface-variant">
                    <strong className="font-body font-semibold text-light-primary">Gemini:</strong> {item.answer}
                  </p>
                </div>
              </div>
            ))}
          </div>

          <p className="font-label text-label-xs text-light-on-surface-variant italic mt-xs">
            * Simulated response for preview. Real Gemini model responses will be powered by Person 4 APIs.
          </p>
        </div>
      )}

      <form onSubmit={handleSubmit} className="pt-sm border-t border-light-outline flex items-center gap-sm">
        <input
          type="text"
          value={inputText}
          onChange={(e) => setInputText(e.target.value)}
          aria-label="Ask Gemini about this post"
          placeholder="Ask Gemini about this post..."
          className="flex-1 h-10 rounded-full bg-light-surface-hover border border-light-outline px-md font-body text-body-sm text-light-on-surface placeholder:text-light-on-surface-variant focus:outline-none focus:ring-2 focus:ring-light-primary"
        />
        <button
          type="submit"
          aria-label="Ask Gemini"
          disabled={!inputText.trim()}
          className="w-10 h-10 rounded-full bg-light-primary text-light-on-primary flex items-center justify-center shrink-0 hover:opacity-95 transition-opacity duration-state-change disabled:opacity-40 disabled:cursor-not-allowed focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-light-primary"
        >
          <span className="material-symbols-outlined text-[18px]">send</span>
        </button>
      </form>
    </section>
  );
};
