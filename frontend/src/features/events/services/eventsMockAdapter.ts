import type {
  CreateEventInput,
  EventRsvpStatus,
  EventsAdapter,
  WardEvent,
} from '../types';

function createEventCover(
  bgStart: string,
  bgEnd: string,
  accent: string,
  title: string,
): string {
  const safe = title.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="800" height="360" viewBox="0 0 800 360">
    <defs>
      <linearGradient id="evg" x1="0%" y1="0%" x2="100%" y2="100%">
        <stop offset="0%" stop-color="${bgStart}" />
        <stop offset="100%" stop-color="${bgEnd}" />
      </linearGradient>
    </defs>
    <rect width="800" height="360" fill="url(#evg)" />
    <circle cx="680" cy="80" r="110" fill="${accent}" opacity="0.22" />
    <path d="M0 280 Q220 220 460 270 T800 245 L800 360 L0 360 Z" fill="${accent}" opacity="0.34" />
    <text x="32" y="320" font-family="Inter, sans-serif" font-size="22" font-weight="600" fill="#FFFEF9" opacity="0.92">${safe}</text>
  </svg>`;
  return `data:image/svg+xml;utf8,${encodeURIComponent(svg)}`;
}

const MONTH_SHORT = [
  'Jan',
  'Feb',
  'Mar',
  'Apr',
  'May',
  'Jun',
  'Jul',
  'Aug',
  'Sep',
  'Oct',
  'Nov',
  'Dec',
];

function parseDateBadge(dateIso: string): { day: string; month: string } {
  const parts = dateIso.split('-');
  if (parts.length === 3) {
    const monthIndex = Number.parseInt(parts[1], 10) - 1;
    const dayNum = Number.parseInt(parts[2], 10);
    if (!Number.isNaN(monthIndex) && !Number.isNaN(dayNum) && MONTH_SHORT[monthIndex]) {
      return {
        day: String(dayNum),
        month: MONTH_SHORT[monthIndex],
      };
    }
  }
  return { day: '15', month: 'Dec' };
}

const INITIAL_MOCK_EVENTS: WardEvent[] = [
  {
    id: 'event-dhulikhel-meetup',
    slug: 'dhulikhel-winter-meetup-trail-cleanup',
    title: 'Dhulikhel Community Winter Meetup & Ward 4 Trail Cleanup',
    description:
      'Join neighbors, students, and Ward 4 volunteers for a morning heritage trail cleanup followed by tea and ward planning at Dhulikhel Bazaar Chowk.',
    coverImageUrl: createEventCover(
      '#1E3D33',
      '#466D5E',
      '#DDD7C7',
      'Dhulikhel Winter Meetup',
    ),
    category: 'community',
    dateIso: '2026-12-12',
    day: '12',
    month: 'Dec',
    startTime: '7:30 AM',
    endTime: '10:30 AM',
    venue: 'Dhulikhel Bazaar Chowk',
    locationLabel: 'Dhulikhel, Kavrepalanchok',
    province: 'Bagmati Province',
    organizerName: 'Ramesh Adhikari & Ward 4 Youth',
    organizerRole: 'Ward 4 Coordinator',
    community: {
      id: 'comm-dhulikhel',
      name: 'Dhulikhel Community',
      slug: 'dhulikhel-community',
    },
    goingCount: 64,
    interestedCount: 118,
    rsvpStatus: 'going',
    isFeatured: true,
  },
  {
    id: 'event-kathmandu-civic-tech',
    slug: 'kathmandu-civic-tech-talk',
    title: 'Kathmandu Civic Tech & Transit Open Forum',
    description:
      'Lightning talks and open Q&A on electric bus routing, ward service digitization, and public air-quality dashboards across Kathmandu Valley.',
    coverImageUrl: createEventCover(
      '#181A17',
      '#1E3D33',
      '#6EE7B7',
      'Kathmandu Civic Tech Talk',
    ),
    category: 'technology',
    dateIso: '2026-12-14',
    day: '14',
    month: 'Dec',
    startTime: '10:00 AM',
    endTime: '12:30 PM',
    venue: 'Pulchowk Campus Hall',
    locationLabel: 'Pulchowk, Lalitpur',
    province: 'Bagmati Province',
    organizerName: 'Pratima Tuladhar',
    organizerRole: 'Transit Coordinator',
    community: {
      id: 'comm-kathmandu-valley',
      name: 'Kathmandu Valley Updates',
      slug: 'kathmandu-valley-updates',
    },
    goingCount: 84,
    interestedCount: 142,
    rsvpStatus: 'none',
  },
  {
    id: 'event-pokhara-phewa',
    slug: 'phewa-northern-inlet-cleanup',
    title: 'Phewa Northern Inlet Cleanup & Bird Count',
    description:
      'Early-morning lakeside conservation drive clearing invasive water hyacinth and logging winter migratory birds near Khapaudi.',
    coverImageUrl: createEventCover(
      '#245347',
      '#3E9B6B',
      '#E8EFEA',
      'Phewa Conservation',
    ),
    category: 'environment',
    dateIso: '2026-12-15',
    day: '15',
    month: 'Dec',
    startTime: '6:45 AM',
    endTime: '9:30 AM',
    venue: 'Khapaudi Boat Landing',
    locationLabel: 'Pokhara, Kaski',
    province: 'Gandaki Province',
    organizerName: 'Anjali Gurung',
    organizerRole: 'Watershed Lead',
    community: {
      id: 'comm-pokhara-lakes',
      name: 'Pokhara & Phewa Conservation',
      slug: 'pokhara-phewa-conservation',
    },
    goingCount: 52,
    interestedCount: 79,
    rsvpStatus: 'interested',
  },
  {
    id: 'event-ku-showcase',
    slug: 'ku-student-winter-showcase',
    title: 'KU Student Winter Project Showcase',
    description:
      'Civil, geomatics, and computer engineering teams present open-source Nepal civic tools, air sensors, and micro-hydro prototypes.',
    coverImageUrl: createEventCover(
      '#1E3D33',
      '#2D4F43',
      '#6EE7B7',
      'KU Winter Showcase',
    ),
    category: 'education',
    dateIso: '2026-12-16',
    day: '16',
    month: 'Dec',
    startTime: '2:00 PM',
    endTime: '5:00 PM',
    venue: 'CV Raman Auditorium, 28 Kilo',
    locationLabel: '28 Kilo, Dhulikhel',
    province: 'Bagmati Province',
    organizerName: 'Prakash Shrestha',
    organizerRole: 'Student Council',
    community: {
      id: 'comm-ku-students',
      name: 'KU Students Community',
      slug: 'ku-students-community',
    },
    goingCount: 152,
    interestedCount: 210,
    rsvpStatus: 'none',
  },
  {
    id: 'event-biratnagar-opendata',
    slug: 'biratnagar-municipal-open-data-sprint',
    title: 'Biratnagar Municipal Open Data Sprint',
    description:
      'Hands-on weekend sprint mapping ward boundaries, public health clinics, and Nepali-Unicode civic datasets for Morang and Sunsari.',
    coverImageUrl: createEventCover(
      '#26463B',
      '#4B5A4F',
      '#C99A2E',
      'Biratnagar Open Data',
    ),
    category: 'civic',
    dateIso: '2026-12-19',
    day: '19',
    month: 'Dec',
    startTime: '11:00 AM',
    endTime: '4:00 PM',
    venue: 'Biratnagar Innovation Hub',
    locationLabel: 'Biratnagar, Morang',
    province: 'Koshi Province',
    organizerName: 'Nabin Karki',
    organizerRole: 'Civic Tech Organizer',
    community: {
      id: 'comm-biratnagar-tech',
      name: 'Eastern Nepal Civic Tech',
      slug: 'eastern-nepal-civic-tech',
    },
    goingCount: 41,
    interestedCount: 68,
    rsvpStatus: 'none',
  },
  {
    id: 'event-lumbini-heritage',
    slug: 'lumbini-artisan-heritage-walk',
    title: 'Lumbini Heritage Trail & Local Artisan Fair',
    description:
      'Guided morning heritage walk followed by a community showcase of traditional Mithila, Tharu, and Lumbini craft cooperatives.',
    coverImageUrl: createEventCover(
      '#4A3B28',
      '#1E3D33',
      '#C99A2E',
      'Lumbini Heritage Walk',
    ),
    category: 'culture',
    dateIso: '2026-12-21',
    day: '21',
    month: 'Dec',
    startTime: '8:30 AM',
    endTime: '1:00 PM',
    venue: 'Maya Devi Garden Gate',
    locationLabel: 'Lumbini, Rupandehi',
    province: 'Lumbini Province',
    organizerName: 'Lumbini Heritage Collective',
    community: {
      id: 'comm-lumbini-heritage',
      name: 'Lumbini Heritage & Culture',
      slug: 'lumbini-heritage-culture',
    },
    goingCount: 95,
    interestedCount: 163,
    rsvpStatus: 'none',
  },
  {
    id: 'event-janakpur-water-townhall',
    slug: 'janakpur-ward-drainage-townhall',
    title: 'Janakpurdham Ward Drainage & Irrigation Townhall',
    description:
      'Public consultation with municipal engineers and farmer cooperatives on winter canal clearing and ward stormwater readiness.',
    coverImageUrl: createEventCover(
      '#2E4C40',
      '#545750',
      '#DDD7C7',
      'Janakpur Townhall',
    ),
    category: 'civic',
    dateIso: '2026-12-23',
    day: '23',
    month: 'Dec',
    startTime: '1:00 PM',
    endTime: '3:30 PM',
    venue: 'Janakpur Municipal Hall',
    locationLabel: 'Janakpurdham, Dhanusha',
    province: 'Madhesh Province',
    organizerName: 'Mithila Civic Forum',
    community: {
      id: 'comm-janakpur-agri',
      name: 'Janakpur Water & Civic Forum',
      slug: 'janakpur-water-agri-network',
    },
    goingCount: 48,
    interestedCount: 73,
    rsvpStatus: 'none',
  },
];

let eventsStore: WardEvent[] = INITIAL_MOCK_EVENTS.map((item) => ({
  ...item,
  community: item.community ? { ...item.community } : undefined,
}));

function toSlug(title: string): string {
  const base = title
    .toLowerCase()
    .trim()
    .replace(/[^a-z0-9\s-]/g, '')
    .replace(/\s+/g, '-')
    .replace(/-+/g, '-');
  return base || `event-${Date.now()}`;
}

export const eventsMockAdapter: EventsAdapter = {
  isMock: true,

  async fetchEvents(): Promise<WardEvent[]> {
    return eventsStore.map((item) => ({
      ...item,
      community: item.community ? { ...item.community } : undefined,
    }));
  },

  async updateRsvp(eventId: string, nextStatus: EventRsvpStatus): Promise<WardEvent> {
    let updated: WardEvent | null = null;

    eventsStore = eventsStore.map((item) => {
      if (item.id !== eventId) return item;
      const prevStatus = item.rsvpStatus;
      if (prevStatus === nextStatus) {
        updated = { ...item };
        return item;
      }

      let goingCount = item.goingCount;
      let interestedCount = item.interestedCount;

      if (prevStatus === 'going') goingCount = Math.max(0, goingCount - 1);
      if (prevStatus === 'interested') interestedCount = Math.max(0, interestedCount - 1);

      if (nextStatus === 'going') goingCount += 1;
      if (nextStatus === 'interested') interestedCount += 1;

      updated = {
        ...item,
        rsvpStatus: nextStatus,
        goingCount,
        interestedCount,
      };
      return updated;
    });

    if (!updated) {
      throw new Error('Event not found.');
    }

    return { ...(updated as WardEvent) };
  },

  async createEvent(input: CreateEventInput): Promise<WardEvent> {
    const { day, month } = parseDateBadge(input.dateIso);
    const created: WardEvent = {
      id: `event-${Date.now()}`,
      slug: `${toSlug(input.title)}-${Date.now().toString().slice(-4)}`,
      title: input.title.trim(),
      description: input.description.trim(),
      coverImageUrl: createEventCover('#1E3D33', '#355E4E', '#E8EFEA', input.title.trim()),
      category: input.category,
      dateIso: input.dateIso,
      day,
      month,
      startTime: input.startTime.trim(),
      endTime: input.endTime.trim(),
      venue: input.venue.trim(),
      locationLabel: input.locationLabel.trim(),
      province: input.province,
      organizerName: input.organizerName.trim(),
      organizerRole: 'Host',
      goingCount: 1,
      interestedCount: 0,
      rsvpStatus: 'going',
    };

    eventsStore = [created, ...eventsStore];
    return { ...created };
  },
};

export function resetEventsMockStore(): void {
  eventsStore = INITIAL_MOCK_EVENTS.map((item) => ({
    ...item,
    community: item.community ? { ...item.community } : undefined,
  }));
}
