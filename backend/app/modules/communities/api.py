"""FastAPI router for Communities, Memberships, Rules, Moderation, and Community Feeds.

Owned by Person 2 (Communities & Engagement).
NOTE: This router is unregistered and exported as ``router``.
Person 1 will register it into the central API router during integration.
"""

from __future__ import annotations

from typing import Any
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.modules.communities import service
from app.modules.communities.models import Community
from app.modules.communities.repository import CommunityRepository
from app.modules.communities.schemas import (
    CommunityCreateRequest,
    CommunityFeedPostRequest,
    CommunityMembershipResponse,
    CommunityModerationActionResponse,
    CommunityReportResponse,
    CommunityResponse,
    CommunityRuleCreateRequest,
    CommunityRuleResponse,
    CommunityRuleUpdateRequest,
    CommunityUpdateRequest,
    CommunityVisibilityRequest,
    CreateReportRequest,
    MemberInviteRequest,
    MemberRoleChangeRequest,
    OwnershipTransferRequest,
    RemovePostRequest,
    ResolveReportRequest,
    StandardResponse,
)
from app.modules.notifications.event_bus import (
    DomainEventBus,
    InMemoryDomainEventBus,
)
from app.services.p2_contracts import (
    AuthenticatedUser,
    CanonicalPostDTO,
    PostServiceProtocol,
    get_current_user,
    get_optional_user,
    get_post_service,
)

# Fallback session dependency for isolated testing or Person 1 get_db wiring
def get_db_session() -> Any:
    # TODO(contract: db_session v1): Wire to Person 1 get_db dependency
    from app.services.p2_contracts import get_db
    return get_db()


_default_event_bus = InMemoryDomainEventBus()


def get_event_bus() -> DomainEventBus:
    # TODO(contract: domain_events v1): Wire to Person 1 central DomainEventBus
    return _default_event_bus


router = APIRouter(prefix="/communities", tags=["communities"])


def _to_community_response(
    c: Community,
    viewer_role: str | None = None,
    viewer_status: str | None = None,
) -> CommunityResponse:
    return CommunityResponse(
        id=c.id,
        slug=c.slug,
        name=c.name,
        description=c.description,
        category=c.category,
        cover_image_url=c.cover_image_url,
        location_label=c.location_label,
        province=c.province,
        access_type=c.access_type,
        member_count=c.member_count,
        posts_per_day=c.posts_per_day,
        created_by_user_id=c.created_by_user_id,
        created_at=c.created_at,
        updated_at=c.updated_at,
        viewer_role=viewer_role,
        viewer_status=viewer_status,
    )


# ---------------------------------------------------------------------------
# 1. Discovery & Community CRUD
# ---------------------------------------------------------------------------

@router.get("", response_model=StandardResponse[list[CommunityResponse]])
def discover_communities(
    category: str | None = Query(default=None),
    province: str | None = Query(default=None),
    q: str | None = Query(default=None),
    trending: bool = Query(default=False),
    ward: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    viewer: AuthenticatedUser | None = Depends(get_optional_user),
    db: Session = Depends(get_db_session),
) -> StandardResponse[list[CommunityResponse]]:
    """Discover communities with visibility filtering, query search, category/province filters, and trending."""
    repo = CommunityRepository(db)
    communities = service.discover_communities(
        repo,
        viewer=viewer,
        category=category,
        province=province,
        query=q,
        trending=trending,
        ward_label=ward,
        limit=limit,
        offset=offset,
    )
    items = [_to_community_response(c) for c in communities]
    return StandardResponse(
        data=items,
        meta={"count": len(items), "limit": limit, "offset": offset},
    )


@router.post("", response_model=StandardResponse[CommunityResponse], status_code=status.HTTP_201_CREATED)
def create_community(
    req: CommunityCreateRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
    event_bus: DomainEventBus = Depends(get_event_bus),
) -> StandardResponse[CommunityResponse]:
    """Create a new community; the creator automatically becomes owner."""
    repo = CommunityRepository(db)
    rules_tuples = [(r.title, r.description) for r in req.rules]
    comm = service.create_community(
        repo,
        user,
        name=req.name,
        description=req.description,
        category=req.category,
        province=req.province,
        location_label=req.location_label,
        access_type=req.access_type,
        cover_image_url=req.cover_image_url,
        rules=rules_tuples,
        event_bus=event_bus,
    )
    return StandardResponse(data=_to_community_response(comm, viewer_role="owner", viewer_status="active"))


@router.get("/{slug_or_id}", response_model=StandardResponse[CommunityResponse])
def get_community_details(
    slug_or_id: str,
    viewer: AuthenticatedUser | None = Depends(get_optional_user),
    db: Session = Depends(get_db_session),
) -> StandardResponse[CommunityResponse]:
    """Get community details with visibility checks (private communities require active membership)."""
    repo = CommunityRepository(db)
    try:
        community, membership = service.get_community_details(repo, slug_or_id, viewer=viewer)
    except LookupError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))
    except PermissionError as err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(err))

    return StandardResponse(
        data=_to_community_response(
            community,
            viewer_role=membership.role if membership else None,
            viewer_status=membership.status if membership else None,
        )
    )


@router.patch("/{slug_or_id}", response_model=StandardResponse[CommunityResponse])
def update_community(
    slug_or_id: str,
    req: CommunityUpdateRequest,
    actor: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> StandardResponse[CommunityResponse]:
    """Update community details (requires community:admin)."""
    repo = CommunityRepository(db)
    try:
        updated = service.update_community(
            repo,
            actor,
            slug_or_id,
            name=req.name,
            description=req.description,
            category=req.category,
            province=req.province,
            location_label=req.location_label,
            cover_image_url=req.cover_image_url,
        )
    except LookupError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))
    except PermissionError as err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(err))

    return StandardResponse(data=_to_community_response(updated))


@router.delete("/{slug_or_id}", response_model=StandardResponse[dict[str, str]])
def archive_community(
    slug_or_id: str,
    actor: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> StandardResponse[dict[str, str]]:
    """Archive / soft-delete community (requires community:owner)."""
    repo = CommunityRepository(db)
    try:
        service.archive_community(repo, actor, slug_or_id)
    except LookupError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))
    except PermissionError as err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(err))

    return StandardResponse(data={"status": "archived", "slug_or_id": slug_or_id})


@router.patch("/{slug_or_id}/visibility", response_model=StandardResponse[CommunityResponse])
def change_visibility(
    slug_or_id: str,
    req: CommunityVisibilityRequest,
    actor: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> StandardResponse[CommunityResponse]:
    """Change community access type between public, private, and restricted (requires community:owner)."""
    repo = CommunityRepository(db)
    try:
        updated = service.change_community_visibility(repo, actor, slug_or_id, req.access_type)
    except LookupError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))
    except PermissionError as err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(err))
    except ValueError as err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(err))

    return StandardResponse(data=_to_community_response(updated))


# ---------------------------------------------------------------------------
# 2. Community Rules
# ---------------------------------------------------------------------------

@router.get("/{slug_or_id}/rules", response_model=StandardResponse[list[CommunityRuleResponse]])
def list_rules(
    slug_or_id: str,
    db: Session = Depends(get_db_session),
) -> StandardResponse[list[CommunityRuleResponse]]:
    """List rules/guidelines of a community."""
    repo = CommunityRepository(db)
    try:
        rules = service.list_community_rules(repo, slug_or_id)
    except LookupError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))

    return StandardResponse(data=[CommunityRuleResponse.model_validate(r) for r in rules])


@router.post("/{slug_or_id}/rules", response_model=StandardResponse[CommunityRuleResponse], status_code=status.HTTP_201_CREATED)
def add_rule(
    slug_or_id: str,
    req: CommunityRuleCreateRequest,
    actor: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> StandardResponse[CommunityRuleResponse]:
    """Add a new community rule (requires community:admin)."""
    repo = CommunityRepository(db)
    try:
        rule = service.add_community_rule(repo, actor, slug_or_id, title=req.title, description=req.description)
    except LookupError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))
    except PermissionError as err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(err))

    return StandardResponse(data=CommunityRuleResponse.model_validate(rule))


@router.patch("/{slug_or_id}/rules/{rule_id}", response_model=StandardResponse[CommunityRuleResponse])
def update_rule(
    slug_or_id: str,
    rule_id: str,
    req: CommunityRuleUpdateRequest,
    actor: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> StandardResponse[CommunityRuleResponse]:
    """Update an existing community rule (requires community:admin)."""
    repo = CommunityRepository(db)
    try:
        rule = service.update_community_rule(
            repo,
            actor,
            slug_or_id,
            rule_id,
            title=req.title,
            description=req.description,
            position=req.position,
        )
    except LookupError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))
    except PermissionError as err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(err))

    return StandardResponse(data=CommunityRuleResponse.model_validate(rule))


@router.delete("/{slug_or_id}/rules/{rule_id}", response_model=StandardResponse[dict[str, bool]])
def delete_rule(
    slug_or_id: str,
    rule_id: str,
    actor: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> StandardResponse[dict[str, bool]]:
    """Delete a community rule (requires community:admin)."""
    repo = CommunityRepository(db)
    try:
        deleted = service.delete_community_rule(repo, actor, slug_or_id, rule_id)
    except LookupError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))
    except PermissionError as err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(err))

    return StandardResponse(data={"deleted": deleted})


# ---------------------------------------------------------------------------
# 3. Memberships Lifecycle & Role Management
# ---------------------------------------------------------------------------

@router.get("/{slug_or_id}/members", response_model=StandardResponse[list[CommunityMembershipResponse]])
def list_memberships(
    slug_or_id: str,
    role: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    viewer: AuthenticatedUser | None = Depends(get_optional_user),
    db: Session = Depends(get_db_session),
) -> StandardResponse[list[CommunityMembershipResponse]]:
    """List memberships with role/status filters. Private communities require active membership."""
    repo = CommunityRepository(db)
    try:
        community, _ = service.get_community_details(repo, slug_or_id, viewer=viewer)
    except LookupError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))
    except PermissionError as err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(err))

    members = repo.list_memberships(community.id, role=role, status=status_filter, limit=limit, offset=offset)
    return StandardResponse(
        data=[CommunityMembershipResponse.model_validate(m) for m in members],
        meta={"count": len(members), "limit": limit, "offset": offset},
    )


@router.post("/{slug_or_id}/join", response_model=StandardResponse[CommunityMembershipResponse])
def join_community(
    slug_or_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
    event_bus: DomainEventBus = Depends(get_event_bus),
) -> StandardResponse[CommunityMembershipResponse]:
    """Join community: public becomes active; private/restricted becomes pending."""
    repo = CommunityRepository(db)
    try:
        membership = service.join_community(repo, user, slug_or_id, event_bus=event_bus)
    except LookupError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))
    except PermissionError as err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(err))

    return StandardResponse(data=CommunityMembershipResponse.model_validate(membership))


@router.post("/{slug_or_id}/requests", response_model=StandardResponse[CommunityMembershipResponse])
def request_to_join(
    slug_or_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
    event_bus: DomainEventBus = Depends(get_event_bus),
) -> StandardResponse[CommunityMembershipResponse]:
    """Submit a membership request for a private/restricted community."""
    repo = CommunityRepository(db)
    try:
        membership = service.request_to_join(repo, user, slug_or_id, event_bus=event_bus)
    except LookupError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))
    except PermissionError as err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(err))

    return StandardResponse(data=CommunityMembershipResponse.model_validate(membership))


@router.post("/{slug_or_id}/requests/{target_user_id}/approve", response_model=StandardResponse[CommunityMembershipResponse])
def approve_request(
    slug_or_id: str,
    target_user_id: str,
    actor: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
    event_bus: DomainEventBus = Depends(get_event_bus),
) -> StandardResponse[CommunityMembershipResponse]:
    """Approve a pending membership request (requires community:moderate)."""
    repo = CommunityRepository(db)
    try:
        membership = service.approve_membership(repo, actor, slug_or_id, target_user_id, event_bus=event_bus)
    except LookupError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))
    except PermissionError as err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(err))

    return StandardResponse(data=CommunityMembershipResponse.model_validate(membership))


@router.post("/{slug_or_id}/requests/{target_user_id}/reject", response_model=StandardResponse[CommunityMembershipResponse])
def reject_request(
    slug_or_id: str,
    target_user_id: str,
    actor: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> StandardResponse[CommunityMembershipResponse]:
    """Reject a pending membership request (requires community:moderate)."""
    repo = CommunityRepository(db)
    try:
        membership = service.reject_membership(repo, actor, slug_or_id, target_user_id)
    except LookupError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))
    except PermissionError as err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(err))

    return StandardResponse(data=CommunityMembershipResponse.model_validate(membership))


@router.post("/{slug_or_id}/leave", response_model=StandardResponse[CommunityMembershipResponse])
def leave_community(
    slug_or_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> StandardResponse[CommunityMembershipResponse]:
    """Leave community; protected against last-owner leaving."""
    repo = CommunityRepository(db)
    try:
        membership = service.leave_community(repo, user, slug_or_id)
    except LookupError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))
    except ValueError as err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(err))

    return StandardResponse(data=CommunityMembershipResponse.model_validate(membership))


@router.post("/{slug_or_id}/invite", response_model=StandardResponse[CommunityMembershipResponse])
def invite_member(
    slug_or_id: str,
    req: MemberInviteRequest,
    actor: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> StandardResponse[CommunityMembershipResponse]:
    """Invite a user to the community (requires community:participate or community:admin)."""
    repo = CommunityRepository(db)
    try:
        membership = service.invite_member(
            repo,
            actor,
            slug_or_id,
            req.user_id,
            target_user_name=req.user_name,
            role=req.role,
        )
    except LookupError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))
    except PermissionError as err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(err))

    return StandardResponse(data=CommunityMembershipResponse.model_validate(membership))


@router.patch("/{slug_or_id}/members/{target_user_id}/role", response_model=StandardResponse[CommunityMembershipResponse])
def change_member_role(
    slug_or_id: str,
    target_user_id: str,
    req: MemberRoleChangeRequest,
    actor: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
    event_bus: DomainEventBus = Depends(get_event_bus),
) -> StandardResponse[CommunityMembershipResponse]:
    """Change member role (requires community:admin; owner roles require community:owner)."""
    repo = CommunityRepository(db)
    try:
        membership = service.change_member_role(
            repo,
            actor,
            slug_or_id,
            target_user_id,
            req.role,
            event_bus=event_bus,
        )
    except LookupError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))
    except PermissionError as err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(err))
    except ValueError as err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(err))

    return StandardResponse(data=CommunityMembershipResponse.model_validate(membership))


@router.post("/{slug_or_id}/transfer-ownership", response_model=StandardResponse[CommunityMembershipResponse])
def transfer_ownership(
    slug_or_id: str,
    req: OwnershipTransferRequest,
    actor: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
    event_bus: DomainEventBus = Depends(get_event_bus),
) -> StandardResponse[CommunityMembershipResponse]:
    """Transfer community ownership to another active member (requires community:owner)."""
    repo = CommunityRepository(db)
    try:
        new_owner = service.transfer_ownership(
            repo,
            actor,
            slug_or_id,
            req.new_owner_user_id,
            event_bus=event_bus,
        )
    except LookupError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))
    except PermissionError as err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(err))
    except ValueError as err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(err))

    return StandardResponse(data=CommunityMembershipResponse.model_validate(new_owner))


@router.post("/{slug_or_id}/members/{target_user_id}/ban", response_model=StandardResponse[CommunityMembershipResponse])
def ban_member(
    slug_or_id: str,
    target_user_id: str,
    actor: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
    event_bus: DomainEventBus = Depends(get_event_bus),
) -> StandardResponse[CommunityMembershipResponse]:
    """Ban a member from the community (requires community:moderate)."""
    repo = CommunityRepository(db)
    try:
        membership = service.ban_member(repo, actor, slug_or_id, target_user_id, event_bus=event_bus)
    except LookupError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))
    except PermissionError as err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(err))
    except ValueError as err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(err))

    return StandardResponse(data=CommunityMembershipResponse.model_validate(membership))


@router.post("/{slug_or_id}/members/{target_user_id}/unban", response_model=StandardResponse[CommunityMembershipResponse])
def unban_member(
    slug_or_id: str,
    target_user_id: str,
    actor: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> StandardResponse[CommunityMembershipResponse]:
    """Unban a member (requires community:moderate)."""
    repo = CommunityRepository(db)
    try:
        membership = service.unban_member(repo, actor, slug_or_id, target_user_id)
    except LookupError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))
    except PermissionError as err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(err))

    return StandardResponse(data=CommunityMembershipResponse.model_validate(membership))


# ---------------------------------------------------------------------------
# 4. Moderation Queue, Action Log, and Post Removal
# ---------------------------------------------------------------------------

@router.post("/{slug_or_id}/reports", response_model=StandardResponse[CommunityReportResponse], status_code=status.HTTP_201_CREATED)
def submit_report(
    slug_or_id: str,
    req: CreateReportRequest,
    reporter: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> StandardResponse[CommunityReportResponse]:
    """Submit a moderation report for a post, comment, or user."""
    repo = CommunityRepository(db)
    try:
        report = service.create_report(
            repo,
            reporter,
            slug_or_id,
            target_type=req.target_type,
            target_id=req.target_id,
            reason=req.reason,
        )
    except LookupError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))

    return StandardResponse(data=CommunityReportResponse.model_validate(report))


@router.get("/{slug_or_id}/reports", response_model=StandardResponse[list[CommunityReportResponse]])
def list_moderator_reports(
    slug_or_id: str,
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    actor: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> StandardResponse[list[CommunityReportResponse]]:
    """List reports in moderator queue (requires community:moderate)."""
    repo = CommunityRepository(db)
    try:
        reports = service.list_reports(repo, actor, slug_or_id, status=status_filter, limit=limit, offset=offset)
    except LookupError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))
    except PermissionError as err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(err))

    return StandardResponse(
        data=[CommunityReportResponse.model_validate(r) for r in reports],
        meta={"count": len(reports), "limit": limit, "offset": offset},
    )


@router.patch("/{slug_or_id}/reports/{report_id}", response_model=StandardResponse[CommunityReportResponse])
def resolve_report(
    slug_or_id: str,
    report_id: str,
    req: ResolveReportRequest,
    actor: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> StandardResponse[CommunityReportResponse]:
    """Resolve or dismiss a moderation report (requires community:moderate)."""
    repo = CommunityRepository(db)
    try:
        report = service.resolve_report(
            repo,
            actor,
            slug_or_id,
            report_id,
            status=req.status,
            resolution_note=req.resolution_note,
        )
    except LookupError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))
    except PermissionError as err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(err))

    return StandardResponse(data=CommunityReportResponse.model_validate(report))


@router.get("/{slug_or_id}/moderation-log", response_model=StandardResponse[list[CommunityModerationActionResponse]])
def list_moderation_log(
    slug_or_id: str,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    actor: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
) -> StandardResponse[list[CommunityModerationActionResponse]]:
    """View moderation action log (requires community:moderate)."""
    repo = CommunityRepository(db)
    try:
        actions = service.list_moderation_actions(repo, actor, slug_or_id, limit=limit, offset=offset)
    except LookupError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))
    except PermissionError as err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(err))

    return StandardResponse(
        data=[CommunityModerationActionResponse.model_validate(a) for a in actions],
        meta={"count": len(actions), "limit": limit, "offset": offset},
    )


@router.delete("/{slug_or_id}/posts/{post_id}", response_model=StandardResponse[dict[str, bool]])
def remove_community_post(
    slug_or_id: str,
    post_id: str,
    req: RemovePostRequest = RemovePostRequest(),
    actor: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
    post_service: PostServiceProtocol = Depends(get_post_service),
    event_bus: DomainEventBus = Depends(get_event_bus),
) -> StandardResponse[dict[str, bool]]:
    """Remove a post from the community via Person 1 PostService moderation (requires community:moderate)."""
    repo = CommunityRepository(db)
    try:
        removed = service.remove_post_from_community(
            repo,
            actor,
            post_service,
            slug_or_id,
            post_id,
            reason=req.reason,
            event_bus=event_bus,
        )
    except LookupError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))
    except PermissionError as err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(err))

    return StandardResponse(data={"removed": removed})


# ---------------------------------------------------------------------------
# 5. Community Feed (via Person 1 Canonical PostService)
# ---------------------------------------------------------------------------

@router.get("/{slug_or_id}/feed", response_model=StandardResponse[list[CanonicalPostDTO]])
def get_community_feed(
    slug_or_id: str,
    cursor: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=50),
    viewer: AuthenticatedUser | None = Depends(get_optional_user),
    db: Session = Depends(get_db_session),
    post_service: PostServiceProtocol = Depends(get_post_service),
) -> StandardResponse[list[CanonicalPostDTO]]:
    """Get community feed via Person 1's PostService. Enforces visibility for private communities."""
    repo = CommunityRepository(db)
    try:
        posts = service.get_community_feed(
            repo,
            post_service,
            slug_or_id,
            viewer=viewer,
            cursor=cursor,
            limit=limit,
        )
    except LookupError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))
    except PermissionError as err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(err))

    return StandardResponse(
        data=posts,
        meta={"count": len(posts), "limit": limit, "cursor": cursor},
    )


@router.post("/{slug_or_id}/feed", response_model=StandardResponse[CanonicalPostDTO], status_code=status.HTTP_201_CREATED)
def create_community_post(
    slug_or_id: str,
    req: CommunityFeedPostRequest,
    author: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db_session),
    post_service: PostServiceProtocol = Depends(get_post_service),
) -> StandardResponse[CanonicalPostDTO]:
    """Create a post inside a community using Person 1's PostService. Never creates a duplicate post table."""
    repo = CommunityRepository(db)
    try:
        post = service.create_community_post(
            repo,
            post_service,
            slug_or_id,
            author=author,
            content=req.content,
            location_label=req.location_label,
            media_url=req.media_url,
        )
    except LookupError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))
    except PermissionError as err:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(err))

    return StandardResponse(data=post)
