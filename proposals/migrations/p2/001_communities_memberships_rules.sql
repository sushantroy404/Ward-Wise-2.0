-- Migration Proposal: Person 2 (Phase 2 — Communities, Memberships, Rules)
-- Location: proposals/migrations/p2/001_communities_memberships_rules.sql
-- Target: Incorporate into Person 1's canonical Alembic revision chain after `users` table.

CREATE TABLE communities (
    id VARCHAR(64) PRIMARY KEY,
    slug VARCHAR(120) NOT NULL UNIQUE,
    name VARCHAR(160) NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    category VARCHAR(40) NOT NULL,
    cover_image_url VARCHAR(500) NOT NULL DEFAULT '',
    location_label VARCHAR(160) NOT NULL DEFAULT '',
    province VARCHAR(80) NOT NULL,
    access_type VARCHAR(24) NOT NULL DEFAULT 'public', -- public | private | restricted
    member_count INTEGER NOT NULL DEFAULT 1,
    posts_per_day DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    created_by_user_id VARCHAR(64) NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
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
    user_id VARCHAR(64) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    user_name VARCHAR(160) NOT NULL DEFAULT '',
    user_avatar_url VARCHAR(500),
    role VARCHAR(24) NOT NULL DEFAULT 'member',   -- owner | admin | moderator | member
    role_label VARCHAR(80),
    status VARCHAR(24) NOT NULL DEFAULT 'active', -- pending | active | banned | left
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
    title VARCHAR(160) NOT NULL DEFAULT '',
    description TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX ix_community_rules_community_id ON community_rules (community_id);
