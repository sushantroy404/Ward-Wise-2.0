# Person 2 Migration Proposal: Communities Domain

## Overview
This proposal introduces schema definitions for the Community domain:
1. `communities`
2. `community_memberships`
3. `community_rules`

## Proposed Down Revision
- Current Head: `e2b5887464d5` (Person 1 Phase 3 canonical social core)
- Proposed Revision: `p2_communities_domain`

## Constraints & Conventions Observed
- Foreign keys:
  - `communities.creator_id` -> `users.id` (`ondelete='RESTRICT'`)
  - `community_memberships.community_id` -> `communities.id` (`ondelete='CASCADE'`)
  - `community_memberships.user_id` -> `users.id` (`ondelete='CASCADE'`)
  - `community_rules.community_id` -> `communities.id` (`ondelete='CASCADE'`)
- Unique constraints:
  - `uq_community_memberships_community_user` on `(community_id, user_id)`
  - `ix_communities_slug` unique index on `communities.slug`
- Enums:
  - `community_category` ('civic', 'local', 'education', 'technology', 'culture', 'environment')
  - `community_visibility` ('public', 'private', 'restricted')
  - `community_member_role` ('owner', 'admin', 'moderator', 'member')
  - `community_membership_status` ('pending', 'active', 'banned', 'left')

## Action for Person 1
Review `proposals/migrations/p2/001_communities_schema_proposal.py` and promote to `backend/migrations/versions/` when ready to integrate and run `alembic upgrade head`.
