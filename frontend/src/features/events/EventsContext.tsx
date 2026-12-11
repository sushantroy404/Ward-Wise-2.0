import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react';
import {
  EventsContext,
  type EventCategoryFilter,
  type EventsContextValue,
} from './events-context';
import { eventsMockAdapter } from './services/eventsMockAdapter';
import type {
  CreateEventInput,
  EventRsvpStatus,
  EventsAdapter,
  WardEvent,
} from './types';

export interface EventsProviderProps {
  children: ReactNode;
  adapter?: EventsAdapter;
}

export function EventsProvider({
  children,
  adapter = eventsMockAdapter,
}: EventsProviderProps) {
  const [events, setEvents] = useState<WardEvent[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [selectedCategory, setSelectedCategory] = useState<EventCategoryFilter>('all');
  const [selectedProvince, setSelectedProvince] = useState<string>('all');
  const [selectedEventId, setSelectedEventId] = useState<string | null>(null);

  const reload = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const data = await adapter.fetchEvents();
      setEvents(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load events.');
    } finally {
      setIsLoading(false);
    }
  }, [adapter]);

  useEffect(() => {
    void reload();
  }, [reload]);

  const provinces = useMemo(() => {
    const set = new Set<string>();
    events.forEach((eventItem) => {
      if (eventItem.province) set.add(eventItem.province);
    });
    return Array.from(set).sort();
  }, [events]);

  const filteredEvents = useMemo(() => {
    const query = searchQuery.trim().toLowerCase();
    return events.filter((eventItem) => {
      if (selectedCategory !== 'all' && eventItem.category !== selectedCategory) {
        return false;
      }
      if (selectedProvince !== 'all' && eventItem.province !== selectedProvince) {
        return false;
      }
      if (!query) return true;

      return [
        eventItem.title,
        eventItem.description,
        eventItem.venue,
        eventItem.locationLabel,
        eventItem.province,
        eventItem.organizerName,
        eventItem.community?.name,
      ]
        .filter(Boolean)
        .join(' ')
        .toLowerCase()
        .includes(query);
    });
  }, [events, searchQuery, selectedCategory, selectedProvince]);

  const featuredEvent = useMemo(() => {
    if (filteredEvents.length === 0) return null;
    return filteredEvents.find((item) => item.isFeatured) ?? null;
  }, [filteredEvents]);

  const upcomingEvents = useMemo(() => {
    if (!featuredEvent) return filteredEvents;
    return filteredEvents.filter((item) => item.id !== featuredEvent.id);
  }, [filteredEvents, featuredEvent]);

  const myUpcomingEvents = useMemo(
    () =>
      events.filter(
        (item) => item.rsvpStatus === 'going' || item.rsvpStatus === 'interested',
      ),
    [events],
  );

  const selectedEvent = useMemo(
    () => events.find((item) => item.id === selectedEventId) ?? null,
    [events, selectedEventId],
  );

  const hasActiveFilters =
    searchQuery.trim().length > 0 ||
    selectedCategory !== 'all' ||
    selectedProvince !== 'all';

  const clearFilters = useCallback(() => {
    setSearchQuery('');
    setSelectedCategory('all');
    setSelectedProvince('all');
  }, []);

  const setRsvp = useCallback(
    async (eventId: string, nextStatus: EventRsvpStatus) => {
      const updated = await adapter.updateRsvp(eventId, nextStatus);
      setEvents((prev) =>
        prev.map((item) => (item.id === updated.id ? updated : item)),
      );
    },
    [adapter],
  );

  const createEvent = useCallback(
    async (input: CreateEventInput): Promise<WardEvent> => {
      const created = await adapter.createEvent(input);
      setEvents((prev) => [created, ...prev]);
      return created;
    },
    [adapter],
  );

  const value = useMemo<EventsContextValue>(
    () => ({
      events,
      filteredEvents,
      featuredEvent,
      upcomingEvents,
      myUpcomingEvents,
      provinces,
      selectedEventId,
      selectedEvent,
      isLoading,
      error,
      searchQuery,
      selectedCategory,
      selectedProvince,
      hasActiveFilters,
      setSearchQuery,
      setSelectedCategory,
      setSelectedProvince,
      setSelectedEventId,
      clearFilters,
      reload,
      setRsvp,
      createEvent,
    }),
    [
      events,
      filteredEvents,
      featuredEvent,
      upcomingEvents,
      myUpcomingEvents,
      provinces,
      selectedEventId,
      selectedEvent,
      isLoading,
      error,
      searchQuery,
      selectedCategory,
      selectedProvince,
      hasActiveFilters,
      clearFilters,
      reload,
      setRsvp,
      createEvent,
    ],
  );

  return <EventsContext.Provider value={value}>{children}</EventsContext.Provider>;
}
