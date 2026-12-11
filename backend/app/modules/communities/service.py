"""Community domain service implementing business rules."""

from datetime import datetime, timezone
from typing import Any, List, Optional, Sequence, Tuple
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.exceptions import (
    BadRequestException,
    ConflictException,
    ForbiddenException,
    NotFoundException,
)
from backend.app.modules.communities.models import (
    Community,
    CommunityMemberRole,
    CommunityMembership,
    CommunityMembershipStatus,
    CommunityRule,
    CommunityVisibility,
)
from backend.app.modules.communities.repository import CommunityRepository
from backend.app.modules.communities.schemas import (
    CommunityCreate,
    CommunityDetailResponse,
    CommunityResponse,
    CommunityRuleCreate,
    CommunityRuleSchema,
    CommunityUpdate,
    MembershipResponse,
)


class CommunityService:
    """Core domain service for community operations."""

    def __init__(self, db: AsyncSession, repo: Optional[CommunityRepository] = None) -> None:
        self.db = db
        self.repo = repo or CommunityRepository(db)

    # -------------------------------------------------------------------------
    # Helper / Permission checking routines
    # -------------------------------------------------------------------------

    async def _require_community(self, community_id: str, load_rules: bool = False) -> Community:
        community = await self.repo.get_by_id(community_id, load_rules=load_rules)
        if not community:
            raise NotFoundException(f"Community with id '{community_id}' not found", code="COMMUNITY_NOT_FOUND")
        return community

    async def _require_membership(self, community_id: str, user_id: str) -> CommunityMembership:
        membership = await self.repo.get_membership(community_id, user_id)
        if not membership:
            raise NotFoundException("Membership record not found", code="MEMBERSHIP_NOT_FOUND")
        return membership

    def _check_is_staff_or_admin(self, user: Any) -> bool:
        """Check if user has system-wide admin privileges.
        TODO(contract: auth vN): will integrate with has_permission or user.role.
        """
        role = getattr(user, "role", None)
        role_value = getattr(role, "value", str(role)).lower() if role else ""
        return role_value in {"admin", "superadmin", "moderator"}

    async def can_view_community(self, community: Community, viewer: Optional[Any]) -> bool:
        """Determine if a viewer has permission to view a community and its posts."""
        if community.visibility == CommunityVisibility.PUBLIC:
            return True

        if not viewer:
            return False

        if self._check_is_staff_or_admin(viewer):
            return True

        viewer_id = str(getattr(viewer, "id", ""))
        membership = await self.repo.get_membership(community.id, viewer_id)
        if membership and membership.status == CommunityMembershipStatus.ACTIVE:
            return True

        return False

    # -------------------------------------------------------------------------
    # Community Lifecycle
    # -------------------------------------------------------------------------

    async def create_community(self, creator: Any, payload: CommunityCreate) -> CommunityDetailResponse:
        """Create a new community and assign creator as owner with active status."""
        creator_id = str(getattr(creator, "id", ""))
        if not creator_id:
            raise ForbiddenException("Authentication required to create a community")

        unique_slug = await self.repo.generate_unique_slug(payload.name)

        community = Community(
            name=payload.name,
            slug=unique_slug,
            description=payload.description,
            category=payload.category,
            visibility=payload.visibility,
            province=payload.province,
            location_label=payload.location_label,
            ward_number=payload.ward_number,
            cover_image_url=payload.cover_image_url,
            member_count=1,
            creator_id=creator_id,
        )
        community = await self.repo.create_community(community)

        # Creator becomes OWNER with ACTIVE status
        owner_membership = CommunityMembership(
            community_id=community.id,
            user_id=creator_id,
            role=CommunityMemberRole.OWNER,
            status=CommunityMembershipStatus.ACTIVE,
            approved_at=datetime.now(timezone.utc),
            approved_by_id=creator_id,
        )
        await self.repo.create_membership(owner_membership)

        # Optional rules creation
        created_rules: List[CommunityRuleSchema] = []
        if payload.rules:
            for idx, r in enumerate(payload.rules):
                rule = CommunityRule(
                    community_id=community.id,
                    title=r.title,
                    description=r.description,
                    order_index=r.order_index or idx,
                )
                rule = await self.repo.add_rule(rule)
                created_rules.append(CommunityRuleSchema.model_validate(rule))

        return CommunityDetailResponse(
            id=community.id,
            name=community.name,
            slug=community.slug,
            description=community.description,
            category=community.category,
            visibility=community.visibility,
            province=community.province,
            location_label=community.location_label,
            ward_number=community.ward_number,
            cover_image_url=community.cover_image_url,
            member_count=community.member_count,
            creator_id=community.creator_id,
            created_at=community.created_at,
            updated_at=community.updated_at,
            rules=created_rules,
            user_membership_status=CommunityMembershipStatus.ACTIVE.value,
            user_role=CommunityMemberRole.OWNER.value,
        )

    async def get_community(
        self, community_id_or_slug: str, viewer: Optional[Any] = None
    ) -> CommunityDetailResponse:
        """Fetch community details if viewer has visibility permissions."""
        community = await self.repo.get_by_id(community_id_or_slug, load_rules=True)
        if not community:
            community = await self.repo.get_by_slug(community_id_or_slug, load_rules=True)

        if not community:
            raise NotFoundException("Community not found", code="COMMUNITY_NOT_FOUND")

        can_view = await self.can_view_community(community, viewer)
        if not can_view:
            raise ForbiddenException("You do not have access to this community", code="COMMUNITY_ACCESS_DENIED")

        user_status = None
        user_role = None
        if viewer:
            viewer_id = str(getattr(viewer, "id", ""))
            mem = await self.repo.get_membership(community.id, viewer_id)
            if mem:
                user_status = mem.status.value
                user_role = mem.role.value

        rules = [CommunityRuleSchema.model_validate(r) for r in community.rules]

        return CommunityDetailResponse(
            id=community.id,
            name=community.name,
            slug=community.slug,
            description=community.description,
            category=community.category,
            visibility=community.visibility,
            province=community.province,
            location_label=community.location_label,
            ward_number=community.ward_number,
            cover_image_url=community.cover_image_url,
            member_count=community.member_count,
            creator_id=community.creator_id,
            created_at=community.created_at,
            updated_at=community.updated_at,
            rules=rules,
            user_membership_status=user_status,
            user_role=user_role,
        )

    async def list_communities(
        self,
        viewer: Optional[Any] = None,
        category: Optional[str] = None,
        ward_number: Optional[int] = None,
        search: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> List[CommunityResponse]:
        """List discovery communities filtering out private/restricted communities viewer cannot see."""
        communities = await self.repo.list_communities(
            category=category,
            ward_number=ward_number,
            search=search,
            limit=limit,
            offset=offset,
        )

        # Batch lookup memberships for viewer to avoid N+1
        viewer_membership_map = {}
        if viewer:
            viewer_id = str(getattr(viewer, "id", ""))
            mems = await self.repo.list_user_memberships(viewer_id, status=CommunityMembershipStatus.ACTIVE)
            viewer_membership_map = {m.community_id: m for m in mems}

        is_staff = self._check_is_staff_or_admin(viewer) if viewer else False

        visible_communities = []
        for c in communities:
            if c.visibility == CommunityVisibility.PUBLIC:
                visible_communities.append(CommunityResponse.model_validate(c))
            elif is_staff:
                visible_communities.append(CommunityResponse.model_validate(c))
            elif c.id in viewer_membership_map:
                visible_communities.append(CommunityResponse.model_validate(c))

        return visible_communities

    async def update_community(
        self,
        actor: Any,
        community_id: str,
        payload: CommunityUpdate,
    ) -> CommunityDetailResponse:
        """Update community details. Only owner or admin can update."""
        community = await self._require_community(community_id, load_rules=True)
        actor_id = str(getattr(actor, "id", ""))

        # Check permission: actor must be community owner/admin or system staff
        if not self._check_is_staff_or_admin(actor):
            membership = await self._require_membership(community.id, actor_id)
            if membership.status != CommunityMembershipStatus.ACTIVE or membership.role not in {
                CommunityMemberRole.OWNER,
                CommunityMemberRole.ADMIN,
            }:
                raise ForbiddenException("Only community owners or admins can update details")

        update_data = payload.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(community, key, value)

        await self.repo.update_community(community)
        return await self.get_community(community.id, viewer=actor)

    # -------------------------------------------------------------------------
    # Membership Actions (Join, Leave, Approve, Reject, Ban, Unban)
    # -------------------------------------------------------------------------

    async def join_community(self, user: Any, community_id: str) -> MembershipResponse:
        """User requests or immediately joins community.

        - Public community: immediately ACTIVE.
        - Private community: sets status to PENDING.
        - Restricted community: sets status to PENDING (unless ward matches or invited).
        - If already BANNED: reject with 403.
        - If already ACTIVE: return existing or conflict.
        """
        community = await self._require_community(community_id)
        user_id = str(getattr(user, "id", ""))
        if not user_id:
            raise ForbiddenException("Authentication required to join community")

        existing = await self.repo.get_membership(community_id, user_id)
        if existing:
            if existing.status == CommunityMembershipStatus.BANNED:
                raise ForbiddenException("You are banned from joining this community", code="USER_BANNED")
            if existing.status == CommunityMembershipStatus.ACTIVE:
                raise ConflictException("You are already an active member of this community")
            if existing.status == CommunityMembershipStatus.PENDING:
                return MembershipResponse.model_validate(existing)

            # If user previously left, reactivate or re-request
            if existing.status == CommunityMembershipStatus.LEFT:
                if community.visibility == CommunityVisibility.PUBLIC:
                    existing.status = CommunityMembershipStatus.ACTIVE
                    existing.approved_at = datetime.now(timezone.utc)
                    await self.repo.update_member_count(community_id)
                else:
                    existing.status = CommunityMembershipStatus.PENDING
                await self.db.flush()
                return MembershipResponse.model_validate(existing)

        # New membership creation
        target_status = (
            CommunityMembershipStatus.ACTIVE
            if community.visibility == CommunityVisibility.PUBLIC
            else CommunityMembershipStatus.PENDING
        )

        new_membership = CommunityMembership(
            community_id=community.id,
            user_id=user_id,
            role=CommunityMemberRole.MEMBER,
            status=target_status,
            approved_at=datetime.now(timezone.utc) if target_status == CommunityMembershipStatus.ACTIVE else None,
        )
        membership = await self.repo.create_membership(new_membership)

        if target_status == CommunityMembershipStatus.ACTIVE:
            await self.repo.update_member_count(community_id)

        return MembershipResponse.model_validate(membership)

    async def approve_membership(self, actor: Any, community_id: str, target_user_id: str) -> MembershipResponse:
        """Approve pending membership request. Only owner or admin can approve."""
        await self._require_community(community_id)
        actor_id = str(getattr(actor, "id", ""))

        if not self._check_is_staff_or_admin(actor):
            actor_mem = await self.repo.get_membership(community_id, actor_id)
            if not actor_mem or actor_mem.status != CommunityMembershipStatus.ACTIVE or actor_mem.role not in {
                CommunityMemberRole.OWNER,
                CommunityMemberRole.ADMIN,
            }:
                raise ForbiddenException("Only owners or admins can approve membership requests")

        target_mem = await self._require_membership(community_id, target_user_id)
        if target_mem.status == CommunityMembershipStatus.ACTIVE:
            return MembershipResponse.model_validate(target_mem)

        if target_mem.status == CommunityMembershipStatus.BANNED:
            raise BadRequestException("Cannot approve a banned user. Unban them first.")

        target_mem.status = CommunityMembershipStatus.ACTIVE
        target_mem.approved_at = datetime.now(timezone.utc)
        target_mem.approved_by_id = actor_id
        await self.db.flush()

        await self.repo.update_member_count(community_id)
        return MembershipResponse.model_validate(target_mem)

    async def reject_membership(self, actor: Any, community_id: str, target_user_id: str) -> None:
        """Reject pending membership request. Only owner or admin can reject."""
        await self._require_community(community_id)
        actor_id = str(getattr(actor, "id", ""))

        if not self._check_is_staff_or_admin(actor):
            actor_mem = await self.repo.get_membership(community_id, actor_id)
            if not actor_mem or actor_mem.status != CommunityMembershipStatus.ACTIVE or actor_mem.role not in {
                CommunityMemberRole.OWNER,
                CommunityMemberRole.ADMIN,
            }:
                raise ForbiddenException("Only owners or admins can reject membership requests")

        target_mem = await self._require_membership(community_id, target_user_id)
        if target_mem.status != CommunityMembershipStatus.PENDING:
            raise BadRequestException("Only pending membership requests can be rejected")

        target_mem.status = CommunityMembershipStatus.LEFT
        await self.db.flush()

    async def leave_community(self, user: Any, community_id: str) -> None:
        """Leave a community.

        Last-owner protection:
        If user is the only active owner, they cannot leave without transferring ownership.
        """
        community = await self._require_community(community_id)
        user_id = str(getattr(user, "id", ""))

        membership = await self._require_membership(community_id, user_id)
        if membership.status != CommunityMembershipStatus.ACTIVE:
            raise BadRequestException("User is not an active member of this community")

        if membership.role == CommunityMemberRole.OWNER:
            active_owners = await self.repo.count_active_owners(community_id)
            if active_owners <= 1:
                raise ForbiddenException(
                    "Cannot leave community as the sole active owner. Transfer ownership first.",
                    code="SOLE_OWNER_CANNOT_LEAVE",
                )

        membership.status = CommunityMembershipStatus.LEFT
        await self.db.flush()
        await self.repo.update_member_count(community_id)

    # -------------------------------------------------------------------------
    # Role Management & Ownership Transfer
    # -------------------------------------------------------------------------

    async def change_member_role(
        self,
        actor: Any,
        community_id: str,
        target_user_id: str,
        new_role: CommunityMemberRole,
    ) -> MembershipResponse:
        """Change a member's role.

        Rules:
        - Only OWNER or ADMIN can change roles.
        - ADMIN cannot change role of an OWNER.
        - Cannot demote the last active OWNER.
        - Transfer of OWNER should be done via transfer_ownership.
        """
        await self._require_community(community_id)
        actor_id = str(getattr(actor, "id", ""))
        is_staff = self._check_is_staff_or_admin(actor)

        actor_role = None
        if not is_staff:
            actor_mem = await self.repo.get_membership(community_id, actor_id)
            if not actor_mem or actor_mem.status != CommunityMembershipStatus.ACTIVE or actor_mem.role not in {
                CommunityMemberRole.OWNER,
                CommunityMemberRole.ADMIN,
            }:
                raise ForbiddenException("Only community owners or admins can change member roles")
            actor_role = actor_mem.role

        target_mem = await self._require_membership(community_id, target_user_id)
        if target_mem.status != CommunityMembershipStatus.ACTIVE:
            raise BadRequestException("Cannot change role of a non-active member")

        # Admin cannot change role of an owner
        if actor_role == CommunityMemberRole.ADMIN and target_mem.role == CommunityMemberRole.OWNER:
            raise ForbiddenException("Admins cannot change the role of an owner")

        # Admin cannot promote anyone to owner
        if actor_role == CommunityMemberRole.ADMIN and new_role == CommunityMemberRole.OWNER:
            raise ForbiddenException("Admins cannot promote members to owner")

        # Last-owner protection
        if target_mem.role == CommunityMemberRole.OWNER and new_role != CommunityMemberRole.OWNER:
            active_owners = await self.repo.count_active_owners(community_id)
            if active_owners <= 1:
                raise ForbiddenException(
                    "Cannot demote the last active owner of the community",
                    code="LAST_OWNER_PROTECTION",
                )

        target_mem.role = new_role
        await self.db.flush()
        return MembershipResponse.model_validate(target_mem)

    async def transfer_ownership(
        self,
        current_owner: Any,
        community_id: str,
        target_user_id: str,
    ) -> MembershipResponse:
        """Transfer community ownership to an active member.

        Current owner is demoted to ADMIN.
        Target user becomes OWNER.
        """
        await self._require_community(community_id)
        owner_id = str(getattr(current_owner, "id", ""))
        is_staff = self._check_is_staff_or_admin(current_owner)

        if not is_staff:
            current_mem = await self.repo.get_membership(community_id, owner_id)
            if not current_mem or current_mem.status != CommunityMembershipStatus.ACTIVE or current_mem.role != CommunityMemberRole.OWNER:
                raise ForbiddenException("Only an active owner can transfer community ownership")
        else:
            current_mem = await self.repo.get_membership(community_id, owner_id)

        if owner_id == target_user_id:
            raise BadRequestException("Cannot transfer ownership to yourself")

        target_mem = await self._require_membership(community_id, target_user_id)
        if target_mem.status != CommunityMembershipStatus.ACTIVE:
            raise BadRequestException("Ownership can only be transferred to an active member")

        # Demote current owner to ADMIN (if existing member record exists)
        if current_mem:
            current_mem.role = CommunityMemberRole.ADMIN

        # Promote target to OWNER
        target_mem.role = CommunityMemberRole.OWNER
        await self.db.flush()
        return MembershipResponse.model_validate(target_mem)

    # -------------------------------------------------------------------------
    # Ban / Unban
    # -------------------------------------------------------------------------

    async def ban_member(
        self,
        actor: Any,
        community_id: str,
        target_user_id: str,
        reason: Optional[str] = "Violation of community rules",
    ) -> MembershipResponse:
        """Ban a member from the community.

        Rules:
        - Only OWNER or ADMIN can ban members.
        - Cannot ban yourself.
        - Admin cannot ban an OWNER or another ADMIN.
        - Cannot ban the sole active OWNER.
        """
        await self._require_community(community_id)
        actor_id = str(getattr(actor, "id", ""))
        if actor_id == target_user_id:
            raise BadRequestException("You cannot ban yourself from a community")

        is_staff = self._check_is_staff_or_admin(actor)
        actor_role = None

        if not is_staff:
            actor_mem = await self.repo.get_membership(community_id, actor_id)
            if not actor_mem or actor_mem.status != CommunityMembershipStatus.ACTIVE or actor_mem.role not in {
                CommunityMemberRole.OWNER,
                CommunityMemberRole.ADMIN,
            }:
                raise ForbiddenException("Only community owners or admins can ban members")
            actor_role = actor_mem.role

        target_mem = await self._require_membership(community_id, target_user_id)

        # Hierarchy checks
        if actor_role == CommunityMemberRole.ADMIN:
            if target_mem.role in {CommunityMemberRole.OWNER, CommunityMemberRole.ADMIN}:
                raise ForbiddenException("Admins cannot ban owners or other admins")

        # Last-owner check
        if target_mem.role == CommunityMemberRole.OWNER:
            active_owners = await self.repo.count_active_owners(community_id)
            if active_owners <= 1:
                raise ForbiddenException("Cannot ban the last active owner", code="LAST_OWNER_PROTECTION")

        target_mem.status = CommunityMembershipStatus.BANNED
        target_mem.banned_at = datetime.now(timezone.utc)
        target_mem.banned_reason = reason
        target_mem.banned_by_id = actor_id
        await self.db.flush()

        await self.repo.update_member_count(community_id)
        return MembershipResponse.model_validate(target_mem)

    async def unban_member(self, actor: Any, community_id: str, target_user_id: str) -> MembershipResponse:
        """Unban a previously banned user."""
        await self._require_community(community_id)
        actor_id = str(getattr(actor, "id", ""))
        is_staff = self._check_is_staff_or_admin(actor)

        if not is_staff:
            actor_mem = await self.repo.get_membership(community_id, actor_id)
            if not actor_mem or actor_mem.status != CommunityMembershipStatus.ACTIVE or actor_mem.role not in {
                CommunityMemberRole.OWNER,
                CommunityMemberRole.ADMIN,
            }:
                raise ForbiddenException("Only community owners or admins can unban members")

        target_mem = await self._require_membership(community_id, target_user_id)
        if target_mem.status != CommunityMembershipStatus.BANNED:
            raise BadRequestException("Target member is not banned")

        target_mem.status = CommunityMembershipStatus.LEFT
        target_mem.banned_at = None
        target_mem.banned_reason = None
        target_mem.banned_by_id = None
        await self.db.flush()

        return MembershipResponse.model_validate(target_mem)

    # -------------------------------------------------------------------------
    # Rules Management
    # -------------------------------------------------------------------------

    async def add_rule(self, actor: Any, community_id: str, payload: CommunityRuleCreate) -> CommunityRuleSchema:
        """Add a guideline rule to the community. Only owner or admin can add."""
        await self._require_community(community_id)
        actor_id = str(getattr(actor, "id", ""))

        if not self._check_is_staff_or_admin(actor):
            actor_mem = await self.repo.get_membership(community_id, actor_id)
            if not actor_mem or actor_mem.status != CommunityMembershipStatus.ACTIVE or actor_mem.role not in {
                CommunityMemberRole.OWNER,
                CommunityMemberRole.ADMIN,
            }:
                raise ForbiddenException("Only community owners or admins can manage rules")

        rule = CommunityRule(
            community_id=community_id,
            title=payload.title,
            description=payload.description,
            order_index=payload.order_index,
        )
        rule = await self.repo.add_rule(rule)
        return CommunityRuleSchema.model_validate(rule)

    async def delete_rule(self, actor: Any, community_id: str, rule_id: str) -> None:
        """Delete a guideline rule from the community."""
        await self._require_community(community_id)
        actor_id = str(getattr(actor, "id", ""))

        if not self._check_is_staff_or_admin(actor):
            actor_mem = await self.repo.get_membership(community_id, actor_id)
            if not actor_mem or actor_mem.status != CommunityMembershipStatus.ACTIVE or actor_mem.role not in {
                CommunityMemberRole.OWNER,
                CommunityMemberRole.ADMIN,
            }:
                raise ForbiddenException("Only community owners or admins can manage rules")

        rule = await self.repo.get_rule(rule_id, community_id)
        if not rule:
            raise NotFoundException("Rule not found")

        await self.repo.delete_rule(rule)
