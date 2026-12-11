export type EventCategory =
  | 'civic'
  | 'community'
  | 'education'
  | 'technology'
  | 'culture'
  | 'environment';

export type EventRsvpStatus = 'none' | 'interested' | 'going';

export interface EventCommunityRef {
  id: string;
  name: string;
  slug: string;
}

export interface WardEvent {
  id: string;
  slug: string;
  title: string;
  description: string;
  coverImageUrl: string;
  category: EventCategory;
  dateIso: string;
  day: string;
  month: string;
  startTime: string;
  endTime: string;
  venue: string;
  locationLabel: string;
  province: string;
  organizerName: string;
  organizerRole?: string;
  community?: EventCommunityRef;
  goingCount: number;
  interestedCount: number;
  rsvpStatus: EventRsvpStatus;
  isFeatured?: boolean;
}

export interface CreateEventInput {
  title: string;
  description: string;
  category: EventCategory;
  dateIso: string;
  startTime: string;
  endTime: string;
  venue: string;
  locationLabel: string;
  province: string;
  organizerName: string;
}

export interface EventsAdapter {
  readonly isMock: boolean;
  fetchEvents: () => Promise<WardEvent[]>;
  updateRsvp: (eventId: string, nextStatus: EventRsvpStatus) => Promise<WardEvent>;
  createEvent: (input: CreateEventInput) => Promise<WardEvent>;
}

export const EVENT_CATEGORY_LABELS: Record<EventCategory, string> = {
  civic: 'Civic & Public',
  community: 'Community Meetup',
  education: 'Education & Campus',
  technology: 'Technology',
  culture: 'Culture & Heritage',
  environment: 'Environment',
};

export const EVENT_PROVINCES = [
  'Koshi Province',
  'Madhesh Province',
  'Bagmati Province',
  'Gandaki Province',
  'Lumbini Province',
  'Karnali Province',
  'Sudurpashchim Province',
] as const;
