-- Migration Proposal: Person 2 (Communities & Engagement)
-- Target: Incorporate into Person 1's canonical Alembic revision chain after `users` table exists.
-- Note: Replace user_id columns with `REFERENCES users(id) ON DELETE CASCADE` where noted
--       (marked TODO(contract: users_table v1)).

CREATE TABLE communities (
    id VARCHAR(64) PRIMARY KEY,
    slug VARCHAR(120) NOT NULL UNIQUE,
    name VARCHAR(160) NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    category VARCHAR(40) NOT NULL,
    cover_image_url VARCHAR(500) NOT NULL DEFAULT '',
    location_label VARCHAR(160) NOT NULL DEFAULT '',
    province VARCHAR(80) NOT NULL,
    access_type VARCHAR(24) NOT NULL DEFAULT 'public',
    member_count INTEGER NOT NULL DEFAULT 1,
    posts_per_day DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    created_by_user_id VARCHAR(64) NOT NULL, -- TODO(contract: users_table v1): REFERENCES users(id)
    is_archived BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX ix_communities_slug ON communities (slug);
CREATE INDEX ix_communities_category ON communities (category);
CREATE INDEX ix_communities_province ON communities (province);

CREATE TABLE community_memberships (
    id VARCHAR(64) PRIMARY KEY,
    community_id VARCHAR(64) NOT NULL REFERENCES communities(id) ON DELETE CASCADE,
    user_id VARCHAR(64) NOT NULL, -- TODO(contract: users_table v1): REFERENCES users(id)
    user_name VARCHAR(160) NOT NULL DEFAULT '',
    user_avatar_url VARCHAR(500),
    role VARCHAR(24) NOT NULL DEFAULT 'member',
    role_label VARCHAR(80),
    status VARCHAR(24) NOT NULL DEFAULT 'joined',
    location_label VARCHAR(160),
    joined_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_community_membership_user UNIQUE (community_id, user_id)
);
CREATE INDEX ix_community_memberships_community_id ON community_memberships (community_id);
CREATE INDEX ix_community_memberships_user_id ON community_memberships (user_id);
CREATE INDEX ix_community_memberships_status ON community_memberships (status);

CREATE TABLE community_rules (
    id VARCHAR(64) PRIMARY KEY,
    community_id VARCHAR(64) NOT NULL REFERENCES communities(id) ON DELETE CASCADE,
    position INTEGER NOT NULL DEFAULT 1,
    text TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX ix_community_rules_community_id ON community_rules (community_id);

CREATE TABLE community_announcements (
    id VARCHAR(64) PRIMARY KEY,
    community_id VARCHAR(64) NOT NULL REFERENCES communities(id) ON DELETE CASCADE,
    author_user_id VARCHAR(64) NOT NULL,
    author_name VARCHAR(160) NOT NULL,
    author_role VARCHAR(80),
    title VARCHAR(200) NOT NULL,
    body TEXT NOT NULL,
    is_pinned BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX ix_community_announcements_community_id ON community_announcements (community_id);

CREATE TABLE community_moderation_actions (
    id VARCHAR(64) PRIMARY KEY,
    community_id VARCHAR(64) NOT NULL REFERENCES communities(id) ON DELETE CASCADE,
    actor_user_id VARCHAR(64) NOT NULL,
    target_type VARCHAR(32) NOT NULL,
    target_id VARCHAR(64) NOT NULL,
    action VARCHAR(40) NOT NULL,
    reason TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX ix_community_moderation_actions_community_id ON community_moderation_actions (community_id);

CREATE TABLE community_reports (
    id VARCHAR(64) PRIMARY KEY,
    community_id VARCHAR(64) NOT NULL REFERENCES communities(id) ON DELETE CASCADE,
    reporter_user_id VARCHAR(64) NOT NULL,
    target_type VARCHAR(32) NOT NULL,
    target_id VARCHAR(64) NOT NULL,
    reason TEXT NOT NULL,
    status VARCHAR(24) NOT NULL DEFAULT 'open',
    resolved_by_user_id VARCHAR(64),
    resolution_note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at TIMESTAMPTZ
);
CREATE INDEX ix_community_reports_community_id ON community_reports (community_id);
CREATE INDEX ix_community_reports_status ON community_reports (status);

CREATE TABLE ward_events (
    id VARCHAR(64) PRIMARY KEY,
    slug VARCHAR(160) NOT NULL UNIQUE,
    title VARCHAR(200) NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    cover_image_url VARCHAR(500) NOT NULL DEFAULT '',
    category VARCHAR(40) NOT NULL,
    date_iso VARCHAR(16) NOT NULL,
    start_time VARCHAR(20) NOT NULL,
    end_time VARCHAR(20) NOT NULL,
    venue VARCHAR(200) NOT NULL,
    location_label VARCHAR(160) NOT NULL,
    province VARCHAR(80) NOT NULL,
    organizer_user_id VARCHAR(64) NOT NULL, -- TODO(contract: users_table v1): REFERENCES users(id)
    organizer_name VARCHAR(160) NOT NULL,
    organizer_role VARCHAR(80),
    community_id VARCHAR(64) REFERENCES communities(id) ON DELETE SET NULL,
    going_count INTEGER NOT NULL DEFAULT 0,
    interested_count INTEGER NOT NULL DEFAULT 0,
    is_featured BOOLEAN NOT NULL DEFAULT FALSE,
    status VARCHAR(24) NOT NULL DEFAULT 'scheduled',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX ix_ward_events_slug ON ward_events (slug);
CREATE INDEX ix_ward_events_category ON ward_events (category);
CREATE INDEX ix_ward_events_date_iso ON ward_events (date_iso);
CREATE INDEX ix_ward_events_province ON ward_events (province);

CREATE TABLE event_rsvps (
    id VARCHAR(64) PRIMARY KEY,
    event_id VARCHAR(64) NOT NULL REFERENCES ward_events(id) ON DELETE CASCADE,
    user_id VARCHAR(64) NOT NULL, -- TODO(contract: users_table v1): REFERENCES users(id)
    user_name VARCHAR(160) NOT NULL DEFAULT '',
    status VARCHAR(24) NOT NULL DEFAULT 'none',
    checked_in BOOLEAN NOT NULL DEFAULT FALSE,
    checked_in_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_event_rsvp_user UNIQUE (event_id, user_id)
);
CREATE INDEX ix_event_rsvps_event_id ON event_rsvps (event_id);
CREATE INDEX ix_event_rsvps_user_id ON event_rsvps (user_id);

CREATE TABLE notifications (
    id VARCHAR(64) PRIMARY KEY,
    recipient_user_id VARCHAR(64) NOT NULL, -- TODO(contract: users_table v1): REFERENCES users(id)
    category VARCHAR(32) NOT NULL,
    actor_user_id VARCHAR(64),
    actor_name VARCHAR(160),
    actor_avatar_url VARCHAR(500),
    message_prefix VARCHAR(200),
    actor_label VARCHAR(160),
    message_middle TEXT NOT NULL,
    context_label VARCHAR(200),
    message_suffix VARCHAR(200),
    target_to VARCHAR(300) NOT NULL DEFAULT '/notifications',
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    read_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX ix_notifications_recipient_user_id ON notifications (recipient_user_id);
CREATE INDEX ix_notifications_is_read ON notifications (is_read);
CREATE INDEX ix_notifications_created_at ON notifications (created_at);

CREATE TABLE notification_preferences (
    id VARCHAR(64) PRIMARY KEY,
    user_id VARCHAR(64) NOT NULL UNIQUE, -- TODO(contract: users_table v1): REFERENCES users(id)
    pinned_announcements BOOLEAN NOT NULL DEFAULT TRUE,
    replies_and_reactions BOOLEAN NOT NULL DEFAULT TRUE,
    civic_and_event_reminders BOOLEAN NOT NULL DEFAULT TRUE,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX ix_notification_preferences_user_id ON notification_preferences (user_id);
