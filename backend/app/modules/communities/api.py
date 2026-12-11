"""Community API router exported from app/modules/communities/api.py.

Conforms to Phase 4 requirements:
- Discovery (list/search/filters/trending/by ward)
- Community CRUD, rules, visibility change
- Memberships: list (role/status filters), join, request-to-join, approve/reject, leave, invite, role change, ban/unban, transfer ownership
- Moderation: reports, moderation queue, post removal via PostService, action logs
- Feed: GET /communities/{id}/feed and POST /communities/{id}/posts using canonical PostService
- Standard envelope & pagination
"""

from typing import Any, List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.dependencies import get_current_user, get_current_user_optional
from backend.app.db.session import get_db
from backend.app.models.post import PostType, PostVisibility
from backend.app.models.user import User
from backend.app.modules.communities.models import (
    CommunityMemberRole,
    CommunityMembershipStatus,
    CommunityReportStatus,
    CommunityVisibility,
)
from backend.app.modules.communities.schemas import (
    BanUserRequest,
    CommunityCreate,
    CommunityDetailResponse,
    CommunityModerationLogResponse,
    CommunityReportCreate,
    CommunityReportResponse,
    CommunityResponse,
    CommunityRuleCreate,
    CommunityRuleSchema,
    CommunityUpdate,
    CommunityVisibilityUpdateRequest,
    MembershipResponse,
    RemoveCommunityPostRequest,
    RoleChangeRequest,
    TransferOwnershipRequest,
)
from backend.app.modules.communities.service import CommunityService
from backend.app.schemas.common import CursorPaginatedResponse, ResponseEnvelope
from backend.app.schemas.post import PostCreate, PostResponse
from backend.app.services.post_service import post_service

router = APIRouter(prefix="/communities", tags=["Communities"])


# ---------------------------------------------------------------------------
# Discovery & CRUD
# ---------------------------------------------------------------------------

@router.post("", response_model=ResponseEnvelope[CommunityDetailResponse], status_code=status.HTTP_201_CREATED)
async def create_community(
    payload: CommunityCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new community."""
    service = CommunityService(db)
    result = await service.create_community(creator=current_user, payload=payload)
    return ResponseEnvelope(data=result, message="Community created successfully")


@router.get("", response_model=ResponseEnvelope[List[CommunityResponse]])
async def list_communities(
    category: Optional[str] = None,
    ward_number: Optional[int] = None,
    search: Optional[str] = None,
    trending: Optional[bool] = Query(False, description="Sort by active member count"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """List communities with visibility filtering, search, category, ward, and trending options."""
    service = CommunityService(db)
    items = await service.list_communities(
        viewer=current_user,
        category=category,
        ward_number=ward_number,
        search=search,
        limit=limit,
        offset=offset,
    )
    return ResponseEnvelope(data=items)


@router.get("/{community_id_or_slug}", response_model=ResponseEnvelope[CommunityDetailResponse])
async def get_community(
    community_id_or_slug: str,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """Get single community details."""
    service = CommunityService(db)
    result = await service.get_community(community_id_or_slug=community_id_or_slug, viewer=current_user)
    return ResponseEnvelope(data=result)


@router.put("/{community_id}", response_model=ResponseEnvelope[CommunityDetailResponse])
async def update_community(
    community_id: str,
    payload: CommunityUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update community details (owner/admin only)."""
    service = CommunityService(db)
    result = await service.update_community(actor=current_user, community_id=community_id, payload=payload)
    return ResponseEnvelope(data=result, message="Community updated successfully")


@router.patch("/{community_id}/visibility", response_model=ResponseEnvelope[CommunityDetailResponse])
async def change_community_visibility(
    community_id: str,
    payload: CommunityVisibilityUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Change community visibility (owner only)."""
    service = CommunityService(db)
    result = await service.change_visibility(actor=current_user, community_id=community_id, new_visibility=payload.visibility)
    return ResponseEnvelope(data=result, message="Visibility changed successfully")


@router.delete("/{community_id}", response_model=ResponseEnvelope[dict], status_code=status.HTTP_200_OK)
async def delete_community(
    community_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete / archive community (owner or system admin only)."""
    service = CommunityService(db)
    await service.delete_community(actor=current_user, community_id=community_id)
    return ResponseEnvelope(data={"deleted": True}, message="Community deleted successfully")


# ---------------------------------------------------------------------------
# Memberships & Role Management
# ---------------------------------------------------------------------------

@router.get("/{community_id}/members", response_model=ResponseEnvelope[List[MembershipResponse]])
async def list_members(
    community_id: str,
    status_filter: Optional[CommunityMembershipStatus] = Query(None, alias="status"),
    role_filter: Optional[CommunityMemberRole] = Query(None, alias="role"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """List community members with optional status and role filters."""
    service = CommunityService(db)
    members = await service.list_memberships(
        actor=current_user,
        community_id=community_id,
        status=status_filter,
        role=role_filter,
        limit=limit,
        offset=offset,
    )
    return ResponseEnvelope(data=list(members))


@router.post("/{community_id}/join", response_model=ResponseEnvelope[MembershipResponse], status_code=status.HTTP_201_CREATED)
async def join_community(
    community_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Join community (immediate active for public, pending for private)."""
    service = CommunityService(db)
    membership = await service.join_community(user=current_user, community_id=community_id)
    return ResponseEnvelope(data=membership, message="Joined community successfully" if membership.status == CommunityMembershipStatus.ACTIVE else "Join request submitted")


@router.post("/{community_id}/request-to-join", response_model=ResponseEnvelope[MembershipResponse], status_code=status.HTTP_201_CREATED)
async def request_to_join(
    community_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Explicit request to join private/restricted community."""
    service = CommunityService(db)
    membership = await service.join_community(user=current_user, community_id=community_id)
    return ResponseEnvelope(data=membership, message="Join request submitted")


@router.post("/{community_id}/members/{user_id}/approve", response_model=ResponseEnvelope[MembershipResponse])
async def approve_membership(
    community_id: str,
    user_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Approve a pending membership request (owner/admin only)."""
    service = CommunityService(db)
    membership = await service.approve_membership(actor=current_user, community_id=community_id, target_user_id=user_id)
    return ResponseEnvelope(data=membership, message="Membership approved")


@router.post("/{community_id}/members/{user_id}/reject", response_model=ResponseEnvelope[dict], status_code=status.HTTP_200_OK)
async def reject_membership(
    community_id: str,
    user_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Reject a pending membership request (owner/admin only)."""
    service = CommunityService(db)
    await service.reject_membership(actor=current_user, community_id=community_id, target_user_id=user_id)
    return ResponseEnvelope(data={"rejected": True}, message="Membership request rejected")


@router.post("/{community_id}/leave", response_model=ResponseEnvelope[dict], status_code=status.HTTP_200_OK)
async def leave_community(
    community_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Leave a community (last-owner protection enforced)."""
    service = CommunityService(db)
    await service.leave_community(user=current_user, community_id=community_id)
    return ResponseEnvelope(data={"left": True}, message="Successfully left community")


@router.post("/{community_id}/invite/{user_id}", response_model=ResponseEnvelope[MembershipResponse])
async def invite_member(
    community_id: str,
    user_id: str,
    role: CommunityMemberRole = Query(CommunityMemberRole.MEMBER),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Invite a user to the community (owner/admin only)."""
    service = CommunityService(db)
    result = await service.invite_member(actor=current_user, community_id=community_id, target_user_id=user_id, role=role)
    return ResponseEnvelope(data=result, message="User invited successfully")


@router.put("/{community_id}/members/{user_id}/role", response_model=ResponseEnvelope[MembershipResponse])
async def change_member_role(
    community_id: str,
    user_id: str,
    payload: RoleChangeRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Change member role (owner/admin only)."""
    service = CommunityService(db)
    result = await service.change_member_role(
        actor=current_user,
        community_id=community_id,
        target_user_id=user_id,
        new_role=payload.new_role,
    )
    return ResponseEnvelope(data=result, message="Member role updated")


@router.post("/{community_id}/transfer-ownership", response_model=ResponseEnvelope[MembershipResponse])
async def transfer_ownership(
    community_id: str,
    payload: TransferOwnershipRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Transfer community ownership to an active member."""
    service = CommunityService(db)
    result = await service.transfer_ownership(
        current_owner=current_user,
        community_id=community_id,
        target_user_id=payload.target_user_id,
    )
    return ResponseEnvelope(data=result, message="Community ownership transferred")


@router.post("/{community_id}/members/{user_id}/ban", response_model=ResponseEnvelope[MembershipResponse])
async def ban_member(
    community_id: str,
    user_id: str,
    payload: BanUserRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Ban member from community (owner/admin/moderator)."""
    service = CommunityService(db)
    result = await service.ban_member(
        actor=current_user,
        community_id=community_id,
        target_user_id=user_id,
        reason=payload.reason,
    )
    return ResponseEnvelope(data=result, message="Member banned from community")


@router.post("/{community_id}/members/{user_id}/unban", response_model=ResponseEnvelope[MembershipResponse])
async def unban_member(
    community_id: str,
    user_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Unban member from community."""
    service = CommunityService(db)
    result = await service.unban_member(
        actor=current_user,
        community_id=community_id,
        target_user_id=user_id,
    )
    return ResponseEnvelope(data=result, message="Member unbanned")


# ---------------------------------------------------------------------------
# Moderation & Reports
# ---------------------------------------------------------------------------

@router.post("/{community_id}/reports", response_model=ResponseEnvelope[CommunityReportResponse], status_code=status.HTTP_201_CREATED)
async def report_community_item(
    community_id: str,
    payload: CommunityReportCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Submit a report for moderation within a community."""
    service = CommunityService(db)
    report = await service.submit_report(
        reporter=current_user,
        community_id=community_id,
        target_type=payload.target_type,
        target_id=payload.target_id,
        reason=payload.reason,
        details=payload.details,
    )
    return ResponseEnvelope(data=report, message="Report submitted to community moderation")


@router.get("/{community_id}/moderation/queue", response_model=ResponseEnvelope[List[CommunityReportResponse]])
async def get_moderation_queue(
    community_id: str,
    status_filter: Optional[CommunityReportStatus] = Query(None, alias="status"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """View moderator reports queue (moderators, admins, owners)."""
    service = CommunityService(db)
    reports = await service.list_moderation_queue(
        actor=current_user,
        community_id=community_id,
        status=status_filter,
        limit=limit,
        offset=offset,
    )
    return ResponseEnvelope(data=list(reports))


@router.delete("/{community_id}/moderation/posts/{post_id}", response_model=ResponseEnvelope[dict])
async def remove_community_post(
    community_id: str,
    post_id: str,
    payload: Optional[RemoveCommunityPostRequest] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Remove a post from the community feed via canonical PostService."""
    service = CommunityService(db)
    reason = payload.reason if payload else "Removed by community moderator"
    await service.remove_post_from_community(
        actor=current_user,
        community_id=community_id,
        post_id=post_id,
        reason=reason,
    )
    return ResponseEnvelope(data={"removed": True}, message="Post removed from community feed")


@router.get("/{community_id}/moderation/logs", response_model=ResponseEnvelope[List[CommunityModerationLogResponse]])
async def get_moderation_logs(
    community_id: str,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """View moderation action audit logs."""
    service = CommunityService(db)
    logs = await service.list_moderation_logs(
        actor=current_user,
        community_id=community_id,
        limit=limit,
        offset=offset,
    )
    return ResponseEnvelope(data=list(logs))


# ---------------------------------------------------------------------------
# Community Rules
# ---------------------------------------------------------------------------

@router.post("/{community_id}/rules", response_model=ResponseEnvelope[CommunityRuleSchema], status_code=status.HTTP_201_CREATED)
async def add_rule(
    community_id: str,
    payload: CommunityRuleCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Add community rule (owner/admin only)."""
    service = CommunityService(db)
    rule = await service.add_rule(actor=current_user, community_id=community_id, payload=payload)
    return ResponseEnvelope(data=rule, message="Rule added")


@router.delete("/{community_id}/rules/{rule_id}", response_model=ResponseEnvelope[dict], status_code=status.HTTP_200_OK)
async def delete_rule(
    community_id: str,
    rule_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete community rule."""
    service = CommunityService(db)
    await service.delete_rule(actor=current_user, community_id=community_id, rule_id=rule_id)
    return ResponseEnvelope(data={"deleted": True}, message="Rule deleted")


# ---------------------------------------------------------------------------
# Community Feed Integration (PostService Integration)
# ---------------------------------------------------------------------------

@router.get("/{community_id}/feed", response_model=ResponseEnvelope[CursorPaginatedResponse[PostResponse]])
async def get_community_feed(
    community_id: str,
    cursor: Optional[str] = Query(None, description="Feed cursor"),
    limit: int = Query(20, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """Fetch community feed using canonical PostService.list_posts_by_source."""
    # Ensure community exists
    comm_service = CommunityService(db)
    community = await comm_service._require_community(community_id)

    feed = await post_service.list_posts_by_source(
        db=db,
        source_type="community",
        source_id=community.id,
        cursor=cursor,
        viewer=current_user,
        limit=limit,
    )
    return ResponseEnvelope(data=feed)


@router.post("/{community_id}/posts", response_model=ResponseEnvelope[PostResponse], status_code=status.HTTP_201_CREATED)
async def create_community_post(
    community_id: str,
    payload: PostCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a post in the community using canonical PostService with source_type='community'."""
    comm_service = CommunityService(db)
    community = await comm_service._require_community(community_id)

    # Check permission to post in community
    can_view = await comm_service.can_view_community(community, current_user)
    if not can_view:
        raise ForbiddenException("You cannot post in a community you are not a member of")

    # Set source parameters
    payload.source_type = "community"
    payload.source_id = community.id
    payload.community_id = community.id

    post = await post_service.create_post(
        db=db,
        source_type="community",
        source_id=community.id,
        author=current_user,
        payload=payload,
    )
    formatted = await post_service.format_post(db, post, current_user=current_user)
    return ResponseEnvelope(data=formatted, message="Post created in community")
