import { SourcePost, GeminiInsightsData } from './types';

/**
 * Realistic demonstration mock data matching the Stitch design reference:
 * design-reference/stitch_facebook_desktop_evergreen_theme/gemini_insights_nepal_social/code.html
 * 
 * DISCLAIMER: This is demonstration data for development purposes.
 * Unverified claims are explicitly flagged and must not be treated as confirmed municipal facts.
 */

export const mockSourcePost: SourcePost = {
  id: 'post-araniko-401',
  author: {
    name: 'Ramesh Adhikari',
    avatarUrl: 'https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=150&auto=format&fit=crop&q=80',
    ward: 'Ward 4',
    municipality: 'Dhulikhel',
  },
  communityName: 'Dhulikhel Community',
  timestamp: '1h',
  locationTag: 'Dhulikhel Ward 4',
  privacy: 'Public',
  content: 'Fresh asphalt patching and retaining wall repair started along the Araniko Highway stretch near Dhulikhel Hospital turnoff this morning. Expect 15-minute single-lane delays until 4:00 PM.',
  mediaUrl: 'https://images.unsplash.com/photo-1541888946425-d0fbb18615f8?w=800&auto=format&fit=crop&q=80',
  mediaAlt: 'Araniko Highway maintenance near Dhulikhel Hospital turnoff',
  reactionCount: 184,
  commentCount: 32,
  shareCount: 14,
};

export const mockGeminiInsights: GeminiInsightsData = {
  postId: 'post-araniko-401',
  analysisStatus: 'Post & Photo Analyzed',
  summary: 'Active daytime road patching and retaining wall reinforcement are underway on the Araniko Highway near Dhulikhel Hospital, with single-lane delays (~15 min) expected until 4:00 PM.',
  keyPoints: [
    {
      label: 'Location',
      value: 'Araniko Highway near Dhulikhel Hospital turnoff (Ward 4).',
    },
    {
      label: 'Traffic flow',
      value: 'Alternating single-lane traffic through 4:00 PM.',
    },
    {
      label: 'Visual evidence',
      value: 'Stone retaining wall work and active road crew cones visible.',
    },
  ],
  backgroundContext: 'Araniko Highway is the primary corridor linking Kathmandu Valley to Kavrepalanchok and Sindhupalchok. Emergency vehicles to Dhulikhel Hospital use this turnoff.',
  claimsWorthVerifying: 'The 4:00 PM completion time and 15-minute delay estimate are based on the poster\'s observation and are not yet confirmed by an official Department of Roads notice.',
  disclaimer: 'AI-generated analysis synthesized from user post and attached photo. Citizen observations should be verified against official notices before planning critical travel.',
  suggestedQuestions: [
    'Are there alternate routes to Banepa?',
    'Which authority manages this highway stretch?',
    'Is hospital ambulance access impacted?',
  ],
  mockAnswers: {
    'Are there alternate routes to Banepa?': 'Commuters heading toward Banepa can use the Panauti–Banepa inner road or Dhulikhel–Sanga bypass depending on vehicle size.',
    'Which authority manages this highway stretch?': 'The Araniko Highway trunk corridor is managed by the Department of Roads (Division Road Office, Bhaktapur/Kavre), with local coordination from Dhulikhel Municipality.',
    'Is hospital ambulance access impacted?': 'Emergency vehicles are typically prioritized through single-lane traffic controls, but community members recommend alerting hospital dispatch or taking the inner link road during peak congestion.',
  },
};
