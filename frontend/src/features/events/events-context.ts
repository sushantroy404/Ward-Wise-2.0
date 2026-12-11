import { createContext } from 'react';
import type {
  CreateEventInput,
  EventCategory,
  EventRsvpStatus,
  WardEvent,
} from './types';

export type EventCategoryFilter = EventCategory | 'all';

export interface EventsContextValue {
  events: WardEvent[];
  filteredEvents: WardEvent[];
  featuredEvent: WardEvent | null;
  upcomingEvents: WardEvent[];
  myUpcomingEvents: WardEvent[];
  provinces: string[];
  selectedEventId: string | null;
  selectedEvent: WardEvent | null;
  isLoading: boolean;
  error: string | null;
  searchQuery: string;
  selectedCategory: EventCategoryFilter;
  selectedProvince: string;
  hasActiveFilters: boolean;
  setSearchQuery: (query: string) => void;
  setSelectedCategory: (category: EventCategoryFilter) => void;
  setSelectedProvince: (province: string) => void;
  setSelectedEventId: (eventId: string | null) => void;
  clearFilters: () => void;
  reload: () => Promise<void>;
  setRsvp: (eventId: string, nextStatus: EventRsvpStatus) => Promise<void>;
  createEvent: (input: CreateEventInput) => Promise<WardEvent>;
}

export const EventsContext = createContext<EventsContextValue | null>(null);
