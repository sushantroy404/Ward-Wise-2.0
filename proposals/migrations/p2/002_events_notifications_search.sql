-- ============================================================================
-- PROPOSAL: Migration 002 - Events, RSVPs, Notifications & Search Indexes
-- Author: Person 2 (Communities & Engagement)
-- Branch: p2/phase3-events-notifications
-- Target: To be reviewed and merged into Person 1's canonical Alembic pipeline
-- ============================================================================

-- Prerequisites:
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- ----------------------------------------------------------------------------
-- 1. Events Table
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS ward_events (
    id VARCHAR(64) PRIMARY KEY,
    slug VARCHAR(160) UNIQUE NOT NULL,
    title VARCHAR(200) NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    cover_image_url VARCHAR(500) NOT NULL DEFAULT '',
    category VARCHAR(40) NOT NULL DEFAULT 'civic',
    starts_at TIMESTAMPTZ NOT NULL,
    ends_at TIMESTAMPTZ NOT NULL,
    date_iso VARCHAR(16) NOT NULL DEFAULT '',
    start_time VARCHAR(20) NOT NULL DEFAULT '',
    end_time VARCHAR(20) NOT NULL DEFAULT '',
    location VARCHAR(200) NOT NULL DEFAULT 'Community Hall',
    venue VARCHAR(200) NOT NULL DEFAULT 'Community Hall',
    location_label VARCHAR(160) NOT NULL DEFAULT 'Ward Center',
    province VARCHAR(80) NOT NULL DEFAULT 'Bagmati',
    online_link VARCHAR(500),
    organizer_user_id VARCHAR(64) NOT NULL, -- TODO(contract: users_table v1): REFERENCES users(id) ON DELETE CASCADE
    organizer_name VARCHAR(160) NOT NULL DEFAULT '',
    organizer_role VARCHAR(80),
    community_id VARCHAR(64) REFERENCES communities(id) ON DELETE SET NULL,
    visibility VARCHAR(24) NOT NULL DEFAULT 'public',
    status VARCHAR(24) NOT NULL DEFAULT 'published',
    capacity INTEGER,
    waitlist_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    going_count INTEGER NOT NULL DEFAULT 0,
    interested_count INTEGER NOT NULL DEFAULT 0,
    waitlist_count INTEGER NOT NULL DEFAULT 0,
    is_featured BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_ward_events_slug ON ward_events(slug);
CREATE INDEX IF NOT EXISTS ix_ward_events_starts_at ON ward_events(starts_at);
CREATE INDEX IF NOT EXISTS ix_ward_events_province ON ward_events(province);
CREATE INDEX IF NOT EXISTS ix_ward_events_category ON ward_events(category);
CREATE INDEX IF NOT EXISTS ix_ward_events_community_id ON ward_events(community_id);
CREATE INDEX IF NOT EXISTS ix_ward_events_status ON ward_events(status);
CREATE INDEX IF NOT EXISTS ix_ward_events_upcoming ON ward_events(province, starts_at ASC) WHERE status != 'cancelled';

-- ----------------------------------------------------------------------------
-- 2. Event RSVPs and Attendance Table
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS event_rsvps (
    id VARCHAR(64) PRIMARY KEY,
    event_id VARCHAR(64) NOT NULL REFERENCES ward_events(id) ON DELETE CASCADE,
    user_id VARCHAR(64) NOT NULL, -- TODO(contract: users_table v1): REFERENCES users(id) ON DELETE CASCADE
    user_name VARCHAR(160) NOT NULL DEFAULT '',
    status VARCHAR(24) NOT NULL DEFAULT 'going', -- going, interested, not_going, waitlist
    waitlist_position INTEGER,
    checked_in BOOLEAN NOT NULL DEFAULT FALSE,
    checked_in_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_event_rsvp_user UNIQUE (event_id, user_id)
);

CREATE INDEX IF NOT EXISTS ix_event_rsvps_event_id ON event_rsvps(event_id);
CREATE INDEX IF NOT EXISTS ix_event_rsvps_user_id ON event_rsvps(user_id);
CREATE INDEX IF NOT EXISTS ix_event_rsvps_waitlist ON event_rsvps(event_id, waitlist_position ASC) WHERE status = 'waitlist';

-- ----------------------------------------------------------------------------
-- 3. Notifications Table
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS notifications (
    id VARCHAR(64) PRIMARY KEY,
    recipient_id VARCHAR(64) NOT NULL, -- TODO(contract: users_table v1): REFERENCES users(id) ON DELETE CASCADE
    type VARCHAR(40) NOT NULL,
    actor_id VARCHAR(64),
    target_type VARCHAR(40),
    target_id VARCHAR(64),
    payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    read_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    actor_name VARCHAR(160),
    actor_avatar_url VARCHAR(500),
    actor_label VARCHAR(160),
    message_prefix VARCHAR(200),
    message_middle TEXT NOT NULL DEFAULT '',
    context_label VARCHAR(200),
    message_suffix VARCHAR(200),
    target_to VARCHAR(300) NOT NULL DEFAULT '/notifications'
);

CREATE INDEX IF NOT EXISTS ix_notifications_recipient_created ON notifications(recipient_id, created_at DESC);
CREATE INDEX IF NOT EXISTS ix_notifications_unread ON notifications(recipient_id) WHERE is_read = FALSE;
CREATE INDEX IF NOT EXISTS ix_notifications_dedup ON notifications(recipient_id, type, target_type, target_id, created_at DESC) WHERE is_read = FALSE;

-- ----------------------------------------------------------------------------
-- 4. Notification Preferences Table
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS notification_preferences (
    id VARCHAR(64) PRIMARY KEY,
    user_id VARCHAR(64) UNIQUE NOT NULL, -- TODO(contract: users_table v1): REFERENCES users(id) ON DELETE CASCADE
    pinned_announcements BOOLEAN NOT NULL DEFAULT TRUE,
    replies_and_reactions BOOLEAN NOT NULL DEFAULT TRUE,
    civic_and_event_reminders BOOLEAN NOT NULL DEFAULT TRUE,
    email_enabled BOOLEAN NOT NULL DEFAULT FALSE,
    push_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_notification_preferences_user_id ON notification_preferences(user_id);

-- ----------------------------------------------------------------------------
-- 5. Search Optimization Indexes (Postgres Full-Text & Trigram)
-- ----------------------------------------------------------------------------
-- Full-Text Search (tsvector GIN)
CREATE INDEX IF NOT EXISTS idx_communities_fts ON communities
USING GIN (to_tsvector('english', coalesce(name, '') || ' ' || coalesce(description, '') || ' ' || coalesce(location_label, '')));

CREATE INDEX IF NOT EXISTS idx_events_fts ON ward_events
USING GIN (to_tsvector('english', coalesce(title, '') || ' ' || coalesce(description, '') || ' ' || coalesce(location, '') || ' ' || coalesce(venue, '')));

-- Trigram Autocomplete / Fuzzy matching (pg_trgm GIN)
CREATE INDEX IF NOT EXISTS idx_communities_name_trgm ON communities USING GIN (name gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_events_title_trgm ON ward_events USING GIN (title gin_trgm_ops);
