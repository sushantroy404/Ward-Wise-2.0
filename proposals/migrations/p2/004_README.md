# Proposal 004: Person 2 Model Drift Fix

## Purpose
Aligns Person 2's SQLAlchemy models (`events`, `event_rsvps`, `community_reports`, `community_moderation_logs`, `notification_preferences`) with the `c8f309a41e9b` Alembic head.

## Changes
1. `events`: Adds `category` (`String(50)`) and `ix_events_category`.
2. `event_rsvps`: Adds `checked_in` (`Boolean`, `server_default=false`) and `checked_in_by_id` (`String(36)`).
3. `community_reports`: Data-preserving column renames (`reviewed_by_id` -> `resolved_by_id`, `reviewed_at` -> `resolved_at`).
4. `community_moderation_logs`: Adds `ix_community_moderation_logs_target_id`.
5. `notification_preferences`: Ensures unique index `ix_notification_preferences_user_id`.

## Verification
- Uses `op.batch_alter_table` for SQLite and PostgreSQL compatibility.
- Includes full `downgrade()` path.
