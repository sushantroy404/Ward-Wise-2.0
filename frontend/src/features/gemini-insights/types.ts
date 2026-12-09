/**
 * Types for Gemini Insights feature (/gemini/:postId)
 * Designed for Nepal Community Network / WardWise 2.0
 */

export interface SourcePostAuthor {
  name: string;
  avatarUrl: string;
  ward: string;
  municipality: string;
}

export interface SourcePost {
  id: string;
  author: SourcePostAuthor;
  communityName: string;
  timestamp: string;
  locationTag: string;
  privacy: string;
  content: string;
  mediaUrl?: string;
  mediaAlt?: string;
  reactionCount: number;
  commentCount: number;
  shareCount: number;
}

export interface KeyPointItem {
  label: string;
  value: string;
}

export interface QAPair {
  id: string;
  question: string;
  answer: string;
  timestamp?: string;
}

export interface GeminiInsightsData {
  postId: string;
  analysisStatus: string;
  summary: string;
  keyPoints: KeyPointItem[];
  backgroundContext: string;
  claimsWorthVerifying: string;
  disclaimer: string;
  suggestedQuestions: string[];
  mockAnswers: Record<string, string>;
}
