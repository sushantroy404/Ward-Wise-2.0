"""FastAPI router for Communities, Memberships, Moderation, and Community Feeds.

Owned by Person 2 (Communities & Engagement).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.schemas.community import (
    CommunityAnnouncementCreate,
    CommunityAnnouncementOut,
    CommunityCreate,
    CommunityDetailOut,
    CommunityMemberOut,
    CommunityOut,
    CommunityPostCreate,
    CommunityPostOut,
    CommunityReportCreate,
    CommunityReportOut,
    CommunityReportResolve,
    CommunityUpdate,
    MembershipUpdateRequest,
    ModerationActionCreate,
    ModerationActionOut,
)
from app.services.communities import service as communities_service
from app.services.p2_contracts import (
    AuthenticatedUser,
    NotificationDispatcherProtocol,
    PostServiceProtocol,
    get_current_user,
    get_db,
    get_notification_dispatcher,
    get_optional_user,
    get_post_service,
)

router = APIRouter(prefix="/communities", tags=["Communities"])


@router.get("", response_model=list[CommunityOut])
def list_communities(
    category: str | None = Query(default=None),
    province: str | None = Query(default=None),
    q: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    viewer: AuthenticatedUser | None = Depends(get_optional_user),
) -> list[CommunityOut]:
    return communities_service.list_communities(
        db,
        viewer_id=viewer.id if viewer else None,
        category=category,
        province=province,
        query=q,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=CommunityOut, status_code=status.HTTP_201_CREATED)
def create_community(
    payload: CommunityCreate,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> CommunityOut:
    return communities_service.create_community(db, payload, current_user)


@router.get("/{slug_or_id}", response_model=CommunityDetailOut)
def get_community_detail(
    slug_or_id: str,
    db: Session = Depends(get_db),
    viewer: AuthenticatedUser | None = Depends(get_optional_user),
    post_service: PostServiceProtocol = Depends(get_post_service),
) -> CommunityDetailOut:
    return communities_service.get_community_detail(
        db, slug_or_id, post_service, viewer_id=viewer.id if viewer else None
    )


@router.patch("/{slug_or_id}", response_model=CommunityOut)
def update_community(
    slug_or_id: str,
    payload: CommunityUpdate,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> CommunityOut:
    return communities_service.update_community(db, slug_or_id, payload, current_user)


@router.post("/{slug_or_id}/membership", response_model=CommunityOut)
def update_membership(
    slug_or_id: str,
    payload: MembershipUpdateRequest,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
    dispatcher: NotificationDispatcherProtocol = Depends(get_notification_dispatcher),
) -> CommunityOut:
    return communities_service.update_membership(
        db, slug_or_id, payload.action, current_user, dispatcher=dispatcher
    )


@router.get("/{slug_or_id}/members", response_model=list[CommunityMemberOut])
def list_community_members(
    slug_or_id: str,
    status_filter: str = Query(default="joined"),
    db: Session = Depends(get_db),
) -> list[CommunityMemberOut]:
    return communities_service.list_members(db, slug_or_id, status_filter=status_filter)


@router.get("/{slug_or_id}/posts", response_model=list[CommunityPostOut])
def list_community_posts(
    slug_or_id: str,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    viewer: AuthenticatedUser | None = Depends(get_optional_user),
    post_service: PostServiceProtocol = Depends(get_post_service),
) -> list[CommunityPostOut]:
    return communities_service.list_community_feed(
        db, slug_or_id, post_service, viewer=viewer, limit=limit, offset=offset
    )


@router.post(
    "/{slug_or_id}/posts",
    response_model=CommunityPostOut,
    status_code=status.HTTP_201_CREATED,
)
def create_community_post(
    slug_or_id: str,
    payload: CommunityPostCreate,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
    post_service: PostServiceProtocol = Depends(get_post_service),
) -> CommunityPostOut:
    return communities_service.create_community_post(
        db, slug_or_id, payload, current_user, post_service
    )


@router.post(
    "/{slug_or_id}/announcements",
    response_model=CommunityAnnouncementOut,
    status_code=status.HTTP_201_CREATED,
)
def create_announcement(
    slug_or_id: str,
    payload: CommunityAnnouncementCreate,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
    dispatcher: NotificationDispatcherProtocol = Depends(get_notification_dispatcher),
) -> CommunityAnnouncementOut:
    return communities_service.create_announcement(
        db, slug_or_id, payload, current_user, dispatcher=dispatcher
    )


@router.post(
    "/{slug_or_id}/moderation/actions",
    response_model=ModerationActionOut,
    status_code=status.HTTP_201_CREATED,
)
def apply_moderation_action(
    slug_or_id: str,
    payload: ModerationActionCreate,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
    dispatcher: NotificationDispatcherProtocol = Depends(get_notification_dispatcher),
) -> ModerationActionOut:
    return communities_service.apply_moderation_action(
        db, slug_or_id, payload, current_user, dispatcher=dispatcher
    )


@router.get("/{slug_or_id}/moderation/actions", response_model=list[ModerationActionOut])
def list_moderation_actions(
    slug_or_id: str,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> list[ModerationActionOut]:
    return communities_service.list_moderation_actions(db, slug_or_id, current_user)


@router.post(
    "/{slug_or_id}/reports",
    response_model=CommunityReportOut,
    status_code=status.HTTP_201_CREATED,
)
def create_report(
    slug_or_id: str,
    payload: CommunityReportCreate,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> CommunityReportOut:
    return communities_service.create_report(db, slug_or_id, payload, current_user)


@router.get("/{slug_or_id}/reports", response_model=list[CommunityReportOut])
def list_reports(
    slug_or_id: str,
    status_filter: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> list[CommunityReportOut]:
    return communities_service.list_reports(
        db, slug_or_id, current_user, status_filter=status_filter
    )


@router.patch("/{slug_or_id}/reports/{report_id}", response_model=CommunityReportOut)
def resolve_report(
    slug_or_id: str,
    report_id: str,
    payload: CommunityReportResolve,
    db: Session = Depends(get_db),
    current_user: AuthenticatedUser = Depends(get_current_user),
) -> CommunityReportOut:
    return communities_service.resolve_report(
        db, slug_or_id, report_id, payload, current_user
    )
