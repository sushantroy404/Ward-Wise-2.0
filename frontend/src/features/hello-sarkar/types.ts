/**
 * Types for Hello Sarkar Grievance Preparation Feature (/hello-sarkar/:postId)
 * Nepal Community Network / WardWise 2.0
 */

export interface SourcePostSummary {
  id: string;
  authorName: string;
  authorAvatarUrl: string;
  communityName: string;
  timestamp: string;
  locationTag: string;
  content: string;
}

export interface AttachedEvidence {
  fileName: string;
  imageUrl: string;
  altText: string;
  sourceLabel: string;
}

export interface GrievanceFormData {
  category: string;
  authority: string;
  province: string;
  districtMunicipality: string;
  ward: string;
  description: string;
  consentChecked: boolean;
}

export interface GrievanceFormErrors {
  category?: string;
  authority?: string;
  province?: string;
  districtMunicipality?: string;
  ward?: string;
  description?: string;
  consentChecked?: string;
}

export interface ChecklistItem {
  id: string;
  label: string;
  isComplete: boolean;
  isExternalLink?: boolean;
}

export interface HelloSarkarInitialData {
  postId: string;
  sourcePost: SourcePostSummary;
  evidence: AttachedEvidence;
  categories: string[];
  authoritySuggestions: string[];
  defaultValues: GrievanceFormData;
  checklist: ChecklistItem[];
}
