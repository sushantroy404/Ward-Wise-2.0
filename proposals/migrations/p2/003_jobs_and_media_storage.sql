-- ============================================================================
-- PROPOSAL: Migration 003 - Engagement Background Jobs & Media Storage Metadata
-- Author: Person 2 (Communities & Engagement)
-- Branch: p2/phase6-engagement-jobs
-- Target: To be reviewed and merged into Person 1's canonical Alembic pipeline
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. Job Idempotency & Execution State Table (Optional for DB-backed JobQueue)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS processed_job_idempotency (
    idempotency_key VARCHAR(160) PRIMARY KEY,
    job_name VARCHAR(100) NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'completed', -- queued, completed, failed
    response_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL DEFAULT (NOW() + INTERVAL '7 days')
);

CREATE INDEX IF NOT EXISTS ix_processed_job_idempotency_expires 
ON processed_job_idempotency(expires_at);

-- ----------------------------------------------------------------------------
-- 2. Media Uploads Registry (Managed by Person 1 StorageService)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS community_media_assets (
    key VARCHAR(255) PRIMARY KEY,
    filename VARCHAR(255) NOT NULL,
    content_type VARCHAR(100) NOT NULL,
    purpose VARCHAR(64) NOT NULL DEFAULT 'community_media',
    is_private BOOLEAN NOT NULL DEFAULT FALSE,
    owner_id VARCHAR(64) NOT NULL,
    entity_type VARCHAR(32), -- community, event
    entity_id VARCHAR(64),
    size_bytes BIGINT NOT NULL DEFAULT 0,
    url VARCHAR(500),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_community_media_entity 
ON community_media_assets(entity_type, entity_id);

CREATE INDEX IF NOT EXISTS ix_community_media_owner 
ON community_media_assets(owner_id);
