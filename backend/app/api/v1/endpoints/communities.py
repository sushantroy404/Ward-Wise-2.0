"""Community API endpoints."""

from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.dependencies import get_current_user, get_current_user_optional
from backend.app.db.session import get_db
from backend.app.models.user import User
from backend.app.modules.communities.models import CommunityMemberRole
from backend.app.modules.communities.schemas import (
    BanUserRequest,
    CommunityCreate,
    CommunityDetailResponse,
    CommunityResponse,
    CommunityRuleCreate,
    CommunityRuleSchema,
    CommunityUpdate,
    MembershipResponse,
    RoleChangeRequest,
    TransferOwnershipRequest,
)
from backend.app.modules.communities.service import CommunityService

router = APIRouter()


@router.post("", response_model=CommunityDetailResponse, status_code=status.HTTP_201_CREATED)
async def create_community(
    payload: CommunityCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new community."""
    service = CommunityService(db)
    return await service.create_community(creator=current_user, payload=payload)


@router.get("", response_model=List[CommunityResponse])
async def list_communities(
    category: Optional[str] = None,
    ward_number: Optional[int] = None,
    search: Optional[str] = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """List communities with visibility filtering."""
    service = CommunityService(db)
    return await service.list_communities(
        viewer=current_user,
        category=category,
        ward_number=ward_number,
        search=search,
        limit=limit,
        offset=offset,
    )


@router.get("/{community_id_or_slug}", response_model=CommunityDetailResponse)
async def get_community(
    community_id_or_slug: str,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """Get single community details."""
    service = CommunityService(db)
    return await service.get_community(community_id_or_slug=community_id_or_slug, viewer=current_user)


@router.put("/{community_id}", response_model=CommunityDetailResponse)
async def update_community(
    community_id: str,
    payload: CommunityUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update community details (owner/admin only)."""
    service = CommunityService(db)
    return await service.update_community(actor=current_user, community_id=community_id, payload=payload)


@router.post("/{community_id}/join", response_model=MembershipResponse, status_code=status.HTTP_201_CREATED)
async def join_community(
    community_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Join community (immediate active for public, pending for private)."""
    service = CommunityService(db)
    return await service.join_community(user=current_user, community_id=community_id)


@router.post("/{community_id}/leave", status_code=status.HTTP_200_OK)
async def leave_community(
    community_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Leave a community (last-owner protection enforced)."""
    service = CommunityService(db)
    await service.leave_community(user=current_user, community_id=community_id)
    return {"message": "Successfully left community"}


@router.post("/{community_id}/members/{user_id}/approve", response_model=MembershipResponse)
async def approve_membership(
    community_id: str,
    user_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Approve a pending membership request (owner/admin only)."""
    service = CommunityService(db)
    return await service.approve_membership(actor=current_user, community_id=community_id, target_user_id=user_id)


@router.post("/{community_id}/members/{user_id}/reject", status_code=status.HTTP_200_OK)
async def reject_membership(
    community_id: str,
    user_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Reject a pending membership request (owner/admin only)."""
    service = CommunityService(db)
    await service.reject_membership(actor=current_user, community_id=community_id, target_user_id=user_id)
    return {"message": "Membership request rejected"}


@router.put("/{community_id}/members/{user_id}/role", response_model=MembershipResponse)
async def change_member_role(
    community_id: str,
    user_id: str,
    payload: RoleChangeRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Change member role (owner/admin only)."""
    service = CommunityService(db)
    return await service.change_member_role(
        actor=current_user,
        community_id=community_id,
        target_user_id=user_id,
        new_role=payload.new_role,
    )


@router.post("/{community_id}/transfer-ownership", response_model=MembershipResponse)
async def transfer_ownership(
    community_id: str,
    payload: TransferOwnershipRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Transfer community ownership to an active member."""
    service = CommunityService(db)
    return await service.transfer_ownership(
        current_owner=current_user,
        community_id=community_id,
        target_user_id=payload.target_user_id,
    )


@router.post("/{community_id}/members/{user_id}/ban", response_model=MembershipResponse)
async def ban_member(
    community_id: str,
    user_id: str,
    payload: BanUserRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Ban member from community (owner/admin only)."""
    service = CommunityService(db)
    return await service.ban_member(
        actor=current_user,
        community_id=community_id,
        target_user_id=user_id,
        reason=payload.reason,
    )


@router.post("/{community_id}/members/{user_id}/unban", response_model=MembershipResponse)
async def unban_member(
    community_id: str,
    user_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Unban member from community."""
    service = CommunityService(db)
    return await service.unban_member(
        actor=current_user,
        community_id=community_id,
        target_user_id=user_id,
    )


@router.post("/{community_id}/rules", response_model=CommunityRuleSchema, status_code=status.HTTP_201_CREATED)
async def add_rule(
    community_id: str,
    payload: CommunityRuleCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Add community rule."""
    service = CommunityService(db)
    return await service.add_rule(actor=current_user, community_id=community_id, payload=payload)


@router.delete("/{community_id}/rules/{rule_id}", status_code=status.HTTP_200_OK)
async def delete_rule(
    community_id: str,
    rule_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete community rule."""
    service = CommunityService(db)
    await service.delete_rule(actor=current_user, community_id=community_id, rule_id=rule_id)
    return {"message": "Rule deleted"}
