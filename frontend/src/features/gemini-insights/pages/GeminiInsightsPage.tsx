import React, { useState } from 'react';
import { GeminiContextHeader } from '../components/GeminiContextHeader';
import { GeminiSourcePostPreview } from '../components/GeminiSourcePostPreview';
import { GeminiSummaryCard } from '../components/GeminiSummaryCard';
import { GeminiVerificationCard } from '../components/GeminiVerificationCard';
import { GeminiQACard } from '../components/GeminiQACard';
import { mockSourcePost, mockGeminiInsights } from '../mockData';
import { SourcePost, GeminiInsightsData } from '../types';

export interface GeminiInsightsPageProps {
  /**
   * Configurable post ID prop to support rendering without requiring an initialized router
   */
  postId?: string;
  initialPost?: SourcePost;
  initialInsights?: GeminiInsightsData;
  onNavigateBack?: () => void;
  onComment?: () => void;
  onShare?: () => void;
}

export const GeminiInsightsPage: React.FC<GeminiInsightsPageProps> = ({
  postId = 'post-araniko-401',
  initialPost = mockSourcePost,
  initialInsights = mockGeminiInsights,
  onNavigateBack,
  onComment,
  onShare,
}) => {
  const [post, setPost] = useState<SourcePost>(initialPost);
  const [insights] = useState<GeminiInsightsData>(initialInsights);

  const handleLike = () => {
    setPost((prev) => ({
      ...prev,
      reactionCount: prev.reactionCount + 1,
    }));
  };

  const handleDefaultBack = () => {
    if (onNavigateBack) {
      onNavigateBack();
    } else if (typeof window !== 'undefined' && window.history.length > 1) {
      window.history.back();
    }
  };

  return (
    <div className="w-full max-w-[1680px] mx-auto px-md sm:px-lg py-md flex flex-col gap-md">
      {/* Contextual Header Bar */}
      <GeminiContextHeader
        title="Gemini Insights"
        subtitle={`Contextual analysis for post #${postId}`}
        statusBadgeText={insights.analysisStatus}
        onBack={handleDefaultBack}
      />

      {/* Responsive 12-Column Grid (7 cols post, 5 cols insights) */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-md items-start">
        {/* Left Column: Source Community Post (7 cols) */}
        <main className="xl:col-span-7 flex flex-col gap-md">
          <GeminiSourcePostPreview
            post={post}
            onLike={handleLike}
            onComment={onComment}
            onShare={onShare}
          />
        </main>

        {/* Right Column: Contextual Gemini Insights Panel (5 cols) */}
        <aside
          aria-label="Gemini Insights Panel"
          className="xl:col-span-5 flex flex-col gap-md"
        >
          {/* Summary & Key Points Card */}
          <GeminiSummaryCard
            summary={insights.summary}
            keyPoints={insights.keyPoints}
          />

          {/* Background Context & Verification Card */}
          <GeminiVerificationCard
            backgroundContext={insights.backgroundContext}
            claimsWorthVerifying={insights.claimsWorthVerifying}
            disclaimer={insights.disclaimer}
          />

          {/* Follow-up Questions & Interactive Q&A Card */}
          <GeminiQACard
            suggestedQuestions={insights.suggestedQuestions}
            mockAnswers={insights.mockAnswers}
          />
        </aside>
      </div>
    </div>
  );
};

export default GeminiInsightsPage;
