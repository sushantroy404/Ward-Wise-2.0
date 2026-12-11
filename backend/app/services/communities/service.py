"""Communities, Memberships, Moderation, Announcements, and Community Feeds service.

Owned by Person 2 (Communities & Engagement).
"""

from __future__ import annotations

import re
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.community import (
    Community,
    CommunityAnnouncement,
    CommunityMembership,
    CommunityModerationAction,
    CommunityReport,
    CommunityRule,
)
from app.models.event import WardEvent
from app.schemas.community import (
    CommunityAdminOut,
    CommunityAnnouncementCreate,
    CommunityAnnouncementOut,
    CommunityCreate,
    CommunityDetailOut,
    CommunityEventSummaryOut,
    CommunityMemberOut,
    CommunityOut,
    CommunityPostCreate,
    CommunityPostOut,
    CommunityReportCreate,
    CommunityReportOut,
    CommunityReportResolve,
    CommunityUpdate,
    ModerationActionCreate,
    ModerationActionOut,
)
from app.schemas.notification import NotificationTriggerCreate
from app.services.notifications.service import emit_notification
from app.services.p2_contracts import (
    AuthenticatedUser,
    CanonicalPostDTO,
    NotificationDispatcherProtocol,
    PostServiceProtocol,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "community"


def _unique_slug(db: Session, name: str) -> str:
    base = _slugify(name)
    candidate = base
    suffix = 2
    while db.scalar(select(Community.id).where(Community.slug == candidate)) is not None:
        candidate = f"{base}-{suffix}"
        suffix += 1
    return candidate


def post_dto_to_out(post: CanonicalPostDTO, community: Community | None = None) -> CommunityPostOut:
    return CommunityPostOut(
        id=post.id,
        author_id=post.author_id,
        author_name=post.author_name,
        author_avatar_url=post.author_avatar_url,
        community_id=post.community_id or (community.id if community else None),
        community_name=post.community_name or (community.name if community else None),
        community_slug=post.community_slug or (community.slug if community else None),
        created_at=post.created_at,
        location_label=post.location_label,
        visibility=post.visibility,
        content=post.content,
        media_type=post.media_type,
        media_url=post.media_url,
        media_alt=post.media_alt,
        like_count=post.like_count,
        comment_count=post.comment_count,
        share_count=post.share_count,
        is_liked=post.is_liked,
        is_saved=post.is_saved,
    )


def _get_community_or_404(db: Session, slug_or_id: str) -> Community:
    community = db.scalar(
        select(Community).where(
            (Community.slug == slug_or_id) | (Community.id == slug_or_id),
            Community.is_archived.is_(False),
        )
    )
    if community is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Community not found.")
    return community


def _get_membership(db: Session, community_id: str, user_id: str) -> CommunityMembership | None:
    return db.scalar(
        select(CommunityMembership).where(
            CommunityMembership.community_id == community_id,
            CommunityMembership.user_id == user_id,
        )
    )


def _require_moderator(db: Session, community_id: str, user: AuthenticatedUser) -> CommunityMembership:
    membership = _get_membership(db, community_id, user.id)
    if (
        membership is None
        or membership.status != "joined"
        or membership.role not in ("admin", "moderator")
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Community moderator or admin permissions required.",
        )
    return membership


def _build_community_out(
    db: Session, community: Community, viewer_id: str | None = None
) -> CommunityOut:
    membership_status = "not_joined"
    if viewer_id:
        m = _get_membership(db, community.id, viewer_id)
        if m is not None and m.status in ("joined", "request_pending", "banned"):
            membership_status = m.status

    admin_rows = db.scalars(
        select(CommunityMembership).where(
            CommunityMembership.community_id == community.id,
            CommunityMembership.status == "joined",
            CommunityMembership.role.in_(("admin", "moderator")),
        )
    ).all()
    admins = [
        CommunityAdminOut(
            id=row.user_id,
            name=row.user_name,
            role=row.role_label or row.role.title(),
            avatar_url=row.user_avatar_url,
        )
        for row in admin_rows
    ]

    pinned = db.scalar(
        select(CommunityAnnouncement)
        .where(
            CommunityAnnouncement.community_id == community.id,
            CommunityAnnouncement.is_pinned.is_(True),
        )
        .order_by(CommunityAnnouncement.created_at.desc())
    )
    pinned_out = CommunityAnnouncementOut.model_validate(pinned) if pinned else None

    return CommunityOut(
        id=community.id,
        slug=community.slug,
        name=community.name,
        description=community.description,
        category=community.category,  # type: ignore[arg-type]
        cover_image_url=community.cover_image_url,
        location_label=community.location_label,
        province=community.province,
        member_count=community.member_count,
        posts_per_day=community.posts_per_day,
        access_type=community.access_type,  # type: ignore[arg-type]
        membership_status=membership_status,  # type: ignore[arg-type]
        admins=admins,
        pinned_announcement=pinned_out,
    )


def list_communities(
    db: Session,
    *,
    viewer_id: str | None = None,
    category: str | None = None,
    province: str | None = None,
    query: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> list[CommunityOut]:
    stmt = select(Community).where(Community.is_archived.is_(False))
    if category and category != "all":
        stmt = stmt.where(Community.category == category)
    if province and province != "all":
        stmt = stmt.where(Community.province == province)
    if query and query.strip():
        pattern = f"%{query.strip()}%"
        stmt = stmt.where(
            Community.name.ilike(pattern)
            | Community.description.ilike(pattern)
            | Community.location_label.ilike(pattern)
        )
    rows = db.scalars(stmt.order_by(Community.member_count.desc()).offset(offset).limit(limit)).all()
    return [_build_community_out(db, row, viewer_id) for row in rows]


def create_community(
    db: Session, payload: CommunityCreate, creator: AuthenticatedUser
) -> CommunityOut:
    slug = _unique_slug(db, payload.name)
    community = Community(
        slug=slug,
        name=payload.name.strip(),
        description=payload.description.strip(),
        category=payload.category,
        cover_image_url=payload.cover_image_url,
        location_label=payload.location_label.strip(),
        province=payload.province.strip(),
        access_type=payload.access_type,
        member_count=1,
        created_by_user_id=creator.id,
    )
    db.add(community)
    db.flush()

    creator_membership = CommunityMembership(
        community_id=community.id,
        user_id=creator.id,
        user_name=creator.name,
        user_avatar_url=creator.avatar_url,
        role="admin",
        role_label="Community Founder",
        status="joined",
        location_label=creator.ward_label or payload.location_label.strip(),
    )
    db.add(creator_membership)

    for idx, rule_text in enumerate(payload.rules, start=1):
        cleaned = rule_text.strip()
        if cleaned:
            db.add(CommunityRule(community_id=community.id, position=idx, text=cleaned))

    db.commit()
    db.refresh(community)
    return _build_community_out(db, community, creator.id)


def update_community(
    db: Session, slug_or_id: str, payload: CommunityUpdate, actor: AuthenticatedUser
) -> CommunityOut:
    community = _get_community_or_404(db, slug_or_id)
    membership = _require_moderator(db, community.id, actor)
    if membership.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only community admins can update community settings.",
        )
    for field in (
        "name",
        "description",
        "category",
        "province",
        "location_label",
        "access_type",
        "cover_image_url",
    ):
        val = getattr(payload, field)
        if val is not None:
            setattr(community, field, val)
    db.add(community)
    db.commit()
    db.refresh(community)
    return _build_community_out(db, community, actor.id)


def get_community_detail(
    db: Session,
    slug_or_id: str,
    post_service: PostServiceProtocol,
    *,
    viewer_id: str | None = None,
) -> CommunityDetailOut:
    community = _get_community_or_404(db, slug_or_id)
    community_out = _build_community_out(db, community, viewer_id)

    can_view_private = community.access_type != "private" or (
        community_out.membership_status == "joined"
    )

    posts: list[CommunityPostOut] = []
    if can_view_private:
        raw_posts = post_service.list_community_posts(community.id, viewer_id=viewer_id, limit=25)
        posts = [post_dto_to_out(p, community) for p in raw_posts]

    announcements = db.scalars(
        select(CommunityAnnouncement)
        .where(CommunityAnnouncement.community_id == community.id)
        .order_by(CommunityAnnouncement.is_pinned.desc(), CommunityAnnouncement.created_at.desc())
    ).all()

    members = db.scalars(
        select(CommunityMembership)
        .where(
            CommunityMembership.community_id == community.id,
            CommunityMembership.status == "joined",
        )
        .order_by(CommunityMembership.joined_at.asc())
    ).all()

    events = db.scalars(
        select(WardEvent)
        .where(WardEvent.community_id == community.id, WardEvent.status == "scheduled")
        .order_by(WardEvent.date_iso.asc())
    ).all()

    rules = db.scalars(
        select(CommunityRule.text)
        .where(CommunityRule.community_id == community.id)
        .order_by(CommunityRule.position.asc())
    ).all()

    return CommunityDetailOut(
        community=community_out,
        posts=posts,
        announcements=[CommunityAnnouncementOut.model_validate(a) for a in announcements],
        members=[
            CommunityMemberOut(
                id=m.id,
                community_id=m.community_id,
                user_id=m.user_id,
                name=m.user_name,
                role=m.role,  # type: ignore[arg-type]
                role_label=m.role_label,
                status=m.status,  # type: ignore[arg-type]
                location_label=m.location_label,
                avatar_url=m.user_avatar_url,
                joined_at=m.joined_at,
            )
            for m in members
        ],
        events=[
            CommunityEventSummaryOut(
                id=e.id,
                slug=e.slug,
                title=e.title,
                date_iso=e.date_iso,
                start_time=e.start_time,
                end_time=e.end_time,
                location_label=e.location_label,
                going_count=e.going_count,
                interested_count=e.interested_count,
            )
            for e in events
        ],
        rules=list(rules),
    )


def update_membership(
    db: Session,
    slug_or_id: str,
    action: str,
    user: AuthenticatedUser,
    *,
    dispatcher: NotificationDispatcherProtocol | None = None,
) -> CommunityOut:
    community = _get_community_or_404(db, slug_or_id)
    membership = _get_membership(db, community.id, user.id)

    if action == "join":
        if membership is not None:
            if membership.status == "banned":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="You are banned from this community.",
                )
            if membership.status == "joined":
                return _build_community_out(db, community, user.id)
            if membership.status == "request_pending":
                return _build_community_out(db, community, user.id)

        next_status = "joined" if community.access_type == "public" else "request_pending"
        if membership is None:
            membership = CommunityMembership(
                community_id=community.id,
                user_id=user.id,
                user_name=user.name,
                user_avatar_url=user.avatar_url,
                role="member",
                status=next_status,
                location_label=user.ward_label,
            )
            db.add(membership)
        else:
            membership.status = next_status
            membership.joined_at = _utcnow()
            db.add(membership)

        if next_status == "joined":
            community.member_count += 1
            db.add(community)
        else:
            # Notify community admins of pending join request
            admins = db.scalars(
                select(CommunityMembership).where(
                    CommunityMembership.community_id == community.id,
                    CommunityMembership.status == "joined",
                    CommunityMembership.role == "admin",
                )
            ).all()
            for admin in admins:
                emit_notification(
                    db,
                    NotificationTriggerCreate(
                        recipient_user_id=admin.user_id,
                        category="follow",
                        actor_user_id=user.id,
                        actor_name=user.name,
                        actor_avatar_url=user.avatar_url,
                        actor_label=user.name,
                        message_middle="requested to join",
                        context_label=community.name,
                        target_to=f"/communities/{community.slug}",
                    ),
                    dispatcher=dispatcher,
                    commit=False,
                )

    elif action == "leave":
        if membership is None or membership.status not in ("joined", "request_pending"):
            return _build_community_out(db, community, user.id)
        if membership.role == "admin" and membership.status == "joined":
            other_admins = db.scalars(
                select(CommunityMembership.id).where(
                    CommunityMembership.community_id == community.id,
                    CommunityMembership.status == "joined",
                    CommunityMembership.role == "admin",
                    CommunityMembership.user_id != user.id,
                )
            ).all()
            if not other_admins:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot leave as the sole admin. Promote another admin first.",
                )
        was_joined = membership.status == "joined"
        membership.status = "left"
        db.add(membership)
        if was_joined and community.member_count > 0:
            community.member_count -= 1
            db.add(community)

    db.commit()
    db.refresh(community)
    return _build_community_out(db, community, user.id)


def list_members(
    db: Session, slug_or_id: str, *, status_filter: str = "joined"
) -> list[CommunityMemberOut]:
    community = _get_community_or_404(db, slug_or_id)
    rows = db.scalars(
        select(CommunityMembership)
        .where(
            CommunityMembership.community_id == community.id,
            CommunityMembership.status == status_filter,
        )
        .order_by(CommunityMembership.joined_at.asc())
    ).all()
    return [
        CommunityMemberOut(
            id=m.id,
            community_id=m.community_id,
            user_id=m.user_id,
            name=m.user_name,
            role=m.role,  # type: ignore[arg-type]
            role_label=m.role_label,
            status=m.status,  # type: ignore[arg-type]
            location_label=m.location_label,
            avatar_url=m.user_avatar_url,
            joined_at=m.joined_at,
        )
        for m in rows
    ]


def list_community_feed(
    db: Session,
    slug_or_id: str,
    post_service: PostServiceProtocol,
    *,
    viewer: AuthenticatedUser | None = None,
    limit: int = 20,
    offset: int = 0,
) -> list[CommunityPostOut]:
    community = _get_community_or_404(db, slug_or_id)
    if community.access_type == "private":
        membership = _get_membership(db, community.id, viewer.id) if viewer else None
        if membership is None or membership.status != "joined":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Join this private community to view its feed.",
            )
    posts = post_service.list_community_posts(
        community.id,
        viewer_id=viewer.id if viewer else None,
        limit=limit,
        offset=offset,
    )
    return [post_dto_to_out(p, community) for p in posts]


def create_community_post(
    db: Session,
    slug_or_id: str,
    payload: CommunityPostCreate,
    author: AuthenticatedUser,
    post_service: PostServiceProtocol,
) -> CommunityPostOut:
    community = _get_community_or_404(db, slug_or_id)
    membership = _get_membership(db, community.id, author.id)
    if membership is None or membership.status != "joined":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You must be a joined member to post in this community.",
        )
    if community.access_type == "restricted" and membership.role not in ("admin", "moderator"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only moderators and admins can post in a restricted community.",
        )
    dto = post_service.create_community_post(
        community_id=community.id,
        author=author,
        content=payload.content.strip(),
        visibility=payload.visibility,
        location_label=payload.location_label or community.location_label,
        media_url=payload.media_url,
    )
    return post_dto_to_out(dto, community)


def create_announcement(
    db: Session,
    slug_or_id: str,
    payload: CommunityAnnouncementCreate,
    actor: AuthenticatedUser,
    *,
    dispatcher: NotificationDispatcherProtocol | None = None,
) -> CommunityAnnouncementOut:
    community = _get_community_or_404(db, slug_or_id)
    actor_membership = _require_moderator(db, community.id, actor)

    announcement = CommunityAnnouncement(
        community_id=community.id,
        author_user_id=actor.id,
        author_name=actor.name,
        author_role=actor_membership.role_label or actor_membership.role.title(),
        title=payload.title.strip(),
        body=payload.body.strip(),
        is_pinned=payload.is_pinned,
    )
    db.add(announcement)
    db.flush()

    joined_members = db.scalars(
        select(CommunityMembership).where(
            CommunityMembership.community_id == community.id,
            CommunityMembership.status == "joined",
            CommunityMembership.user_id != actor.id,
        )
    ).all()
    for member in joined_members:
        emit_notification(
            db,
            NotificationTriggerCreate(
                recipient_user_id=member.user_id,
                category="announcement",
                actor_user_id=actor.id,
                actor_name=actor.name,
                actor_label=community.name,
                message_middle="posted a new announcement:",
                context_label=announcement.title,
                target_to=f"/communities/{community.slug}",
            ),
            dispatcher=dispatcher,
            commit=False,
        )

    db.commit()
    db.refresh(announcement)
    return CommunityAnnouncementOut.model_validate(announcement)


def apply_moderation_action(
    db: Session,
    slug_or_id: str,
    payload: ModerationActionCreate,
    actor: AuthenticatedUser,
    *,
    dispatcher: NotificationDispatcherProtocol | None = None,
) -> ModerationActionOut:
    community = _get_community_or_404(db, slug_or_id)
    _require_moderator(db, community.id, actor)

    if payload.target_type == "member":
        target_membership = _get_membership(db, community.id, payload.target_id)
        if target_membership is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Target member not found in this community.",
            )
        if payload.action == "approve_member":
            if target_membership.status == "request_pending":
                target_membership.status = "joined"
                target_membership.joined_at = _utcnow()
                community.member_count += 1
                emit_notification(
                    db,
                    NotificationTriggerCreate(
                        recipient_user_id=target_membership.user_id,
                        category="follow",
                        actor_user_id=actor.id,
                        actor_name=actor.name,
                        actor_label=community.name,
                        message_middle="approved your request to join",
                        context_label=community.name,
                        target_to=f"/communities/{community.slug}",
                    ),
                    dispatcher=dispatcher,
                    commit=False,
                )
        elif payload.action == "reject_member":
            if target_membership.status == "request_pending":
                target_membership.status = "left"
        elif payload.action == "ban":
            if target_membership.role == "admin":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot ban a community admin.",
                )
            was_joined = target_membership.status == "joined"
            target_membership.status = "banned"
            if was_joined and community.member_count > 0:
                community.member_count -= 1
        elif payload.action == "unban":
            if target_membership.status == "banned":
                target_membership.status = "left"
        elif payload.action == "promote_moderator":
            if target_membership.status == "joined":
                target_membership.role = "moderator"
                target_membership.role_label = "Moderator"
        elif payload.action == "demote_member":
            if target_membership.role == "moderator":
                target_membership.role = "member"
                target_membership.role_label = None
        db.add(target_membership)
        db.add(community)

    elif payload.target_type == "announcement":
        announcement = db.scalar(
            select(CommunityAnnouncement).where(
                CommunityAnnouncement.id == payload.target_id,
                CommunityAnnouncement.community_id == community.id,
            )
        )
        if announcement is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Target announcement not found.",
            )
        if payload.action == "pin_announcement":
            announcement.is_pinned = True
        elif payload.action == "unpin_announcement":
            announcement.is_pinned = False
        db.add(announcement)

    audit = CommunityModerationAction(
        community_id=community.id,
        actor_user_id=actor.id,
        target_type=payload.target_type,
        target_id=payload.target_id,
        action=payload.action,
        reason=payload.reason,
    )
    db.add(audit)
    db.commit()
    db.refresh(audit)
    return ModerationActionOut.model_validate(audit)


def list_moderation_actions(
    db: Session, slug_or_id: str, actor: AuthenticatedUser
) -> list[ModerationActionOut]:
    community = _get_community_or_404(db, slug_or_id)
    _require_moderator(db, community.id, actor)
    rows = db.scalars(
        select(CommunityModerationAction)
        .where(CommunityModerationAction.community_id == community.id)
        .order_by(CommunityModerationAction.created_at.desc())
    ).all()
    return [ModerationActionOut.model_validate(r) for r in rows]


def create_report(
    db: Session,
    slug_or_id: str,
    payload: CommunityReportCreate,
    reporter: AuthenticatedUser,
) -> CommunityReportOut:
    community = _get_community_or_404(db, slug_or_id)
    report = CommunityReport(
        community_id=community.id,
        reporter_user_id=reporter.id,
        target_type=payload.target_type,
        target_id=payload.target_id,
        reason=payload.reason.strip(),
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return CommunityReportOut.model_validate(report)


def list_reports(
    db: Session,
    slug_or_id: str,
    actor: AuthenticatedUser,
    *,
    status_filter: str | None = None,
) -> list[CommunityReportOut]:
    community = _get_community_or_404(db, slug_or_id)
    _require_moderator(db, community.id, actor)
    stmt = select(CommunityReport).where(CommunityReport.community_id == community.id)
    if status_filter:
        stmt = stmt.where(CommunityReport.status == status_filter)
    rows = db.scalars(stmt.order_by(CommunityReport.created_at.desc())).all()
    return [CommunityReportOut.model_validate(r) for r in rows]


def resolve_report(
    db: Session,
    slug_or_id: str,
    report_id: str,
    payload: CommunityReportResolve,
    actor: AuthenticatedUser,
) -> CommunityReportOut:
    community = _get_community_or_404(db, slug_or_id)
    _require_moderator(db, community.id, actor)
    report = db.scalar(
        select(CommunityReport).where(
            CommunityReport.id == report_id,
            CommunityReport.community_id == community.id,
        )
    )
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    report.status = payload.status
    report.resolved_by_user_id = actor.id
    report.resolution_note = payload.resolution_note
    report.resolved_at = _utcnow()
    db.add(report)
    db.commit()
    db.refresh(report)
    return CommunityReportOut.model_validate(report)
