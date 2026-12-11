import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Union
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.exceptions import ForbiddenException, NotFoundException
from backend.app.core.pagination import decode_feed_cursor, encode_feed_cursor
from backend.app.models.post import (
    Post,
    PostScope,
    PostSourceType,
    PostStatus,
    PostType,
    PostVisibility,
)
from backend.app.models.user import User
from backend.app.schemas.common import CursorPaginatedResponse, PaginatedResponse, PaginationParams
from backend.app.schemas.post import FeedFilterParams, PostCreate, PostResponse, PostUpdate
from backend.app.services.visibility_resolver import visibility_resolver


class FakePostService:
    """In-memory Fake implementation of PostService for parallel developers (P2, P3).

    Enables testing without touching the database while preserving all contract guarantees:
    - Canonical create_post(source_type, source_id, author, payload, *, system=False)
    - SourceVisibilityResolver integration
    - Cursor pagination and filtering
    - Soft delete and restore
    - Reaction toggles and bookmark/save
    """

    def __init__(self) -> None:
        self.posts: Dict[str, Post] = {}
        self.reactions: Dict[str, List[Dict[str, Any]]] = {}  # post_id -> list of reaction dicts
        self.saved_posts: Dict[str, set] = {}  # user_id -> set of post_ids

    def reset(self) -> None:
        self.posts.clear()
        self.reactions.clear()
        self.saved_posts.clear()

    async def create_post(
        self,
        db: Optional[AsyncSession] = None,
        source_type: Union[str, PostSourceType] = PostSourceType.GLOBAL,
        source_id: Optional[str] = None,
        author: Optional[User] = None,
        payload: Optional[Union[PostCreate, Dict[str, Any]]] = None,
        *,
        system: bool = False,
    ) -> Post:
        # Backwards compatible arg check
        if isinstance(source_type, AsyncSession):
            actual_author = source_id  # 2nd arg was author
            post_in = author  # 3rd arg was post_in
            actual_source_type = post_in.source_type if hasattr(post_in, "source_type") else PostSourceType.GLOBAL
            actual_source_id = post_in.source_id if hasattr(post_in, "source_id") else None
            system = False
        else:
            actual_source_type = source_type
            actual_source_id = source_id
            actual_author = author
            post_in = payload

        if isinstance(post_in, dict):
            post_in = PostCreate(**post_in)
        elif post_in is None:
            raise ValueError("Post payload is required")

        if not system and actual_author is None:
            raise ValueError("Author is required for non-system posts")

        post_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc)
        body = post_in.get_body()

        post = Post(
            id=post_id,
            author_id=actual_author.id if actual_author else None,
            type=post_in.type or PostType.TEXT,
            body=body,
            content=body,
            language=post_in.language or "ne",
            source_type=str(actual_source_type.value if hasattr(actual_source_type, "value") else actual_source_type),
            source_id=actual_source_id,
            status=post_in.status or PostStatus.PUBLISHED,
            scope=post_in.scope or PostScope.WARD,
            visibility=post_in.visibility or PostVisibility.PUBLIC,
            ward_number=post_in.ward_number,
            location_label=post_in.location_label,
            media_attachments=getattr(post_in, "media_attachments", []) or [],
            moderation_flags=getattr(post_in, "moderation_flags", {}) or {},
            like_count=0,
            comment_count=0,
            share_count=0,
            created_at=now,
            updated_at=now,
            is_deleted=False,
            deleted_at=None,
        )
        post.author = actual_author
        self.posts[post_id] = post
        return post

    async def get_post(
        self,
        db: Optional[AsyncSession],
        post_id: str,
        current_user: Optional[User] = None,
        *,
        include_deleted: bool = False,
    ) -> Post:
        post = self.posts.get(post_id)
        if not post:
            raise NotFoundException(f"Post with id '{post_id}' not found")
        if post.is_deleted and not include_deleted:
            raise NotFoundException(f"Post with id '{post_id}' not found")

        # Visibility resolver check
        can_view = await visibility_resolver.can_view(db, post.source_type, post.source_id, current_user, post)
        if not can_view:
            raise ForbiddenException("You do not have permission to view this post")

        return post

    async def list_global_feed(
        self,
        db: Optional[AsyncSession] = None,
        cursor: Optional[str] = None,
        viewer: Optional[User] = None,
        limit: int = 20,
        filters: Optional[FeedFilterParams] = None,
        # Backwards compatible signature support:
        params: Optional[FeedFilterParams] = None,
        current_user: Optional[User] = None,
    ) -> Union[CursorPaginatedResponse[PostResponse], PaginatedResponse[PostResponse]]:
        actual_viewer = viewer or current_user
        actual_filters = filters or params
        actual_cursor = cursor or (actual_filters.cursor if actual_filters else None)
        actual_limit = limit if limit != 20 else (getattr(actual_filters, "page_size", 20) if actual_filters else 20)

        # Filter posts
        visible_posts: List[Post] = []
        for post in self.posts.values():
            if post.is_deleted:
                continue
            if post.status != PostStatus.PUBLISHED:
                continue
            if actual_filters:
                if actual_filters.scope and post.scope != actual_filters.scope:
                    continue
                if actual_filters.ward_number is not None and post.ward_number != actual_filters.ward_number:
                    continue
                if actual_filters.source_type and post.source_type != actual_filters.source_type:
                    continue

            can_view = await visibility_resolver.can_view(db, post.source_type, post.source_id, actual_viewer, post)
            if can_view:
                visible_posts.append(post)

        # Sort descending by (created_at, id)
        visible_posts.sort(key=lambda p: (p.created_at, p.id), reverse=True)

        start_idx = 0
        if actual_cursor:
            c_time, c_id = decode_feed_cursor(actual_cursor)
            for idx, p in enumerate(visible_posts):
                if (p.created_at < c_time) or (p.created_at == c_time and p.id < c_id):
                    start_idx = idx
                    break
            else:
                start_idx = len(visible_posts)

        sliced = visible_posts[start_idx : start_idx + actual_limit + 1]
        has_more = len(sliced) > actual_limit
        items = sliced[:actual_limit]

        next_cursor = None
        if has_more and items:
            last = items[-1]
            next_cursor = encode_feed_cursor(last.created_at, last.id)

        responses = [self.to_response(p, actual_viewer) for p in items]

        if actual_cursor is not None or (actual_filters and actual_filters.cursor is not None):
            return CursorPaginatedResponse(items=responses, next_cursor=next_cursor, has_more=has_more)

        if actual_filters and (actual_filters.page != 1 or actual_filters.page_size != 20):
            return PaginatedResponse(
                items=responses,
                total=len(visible_posts),
                page=actual_filters.page,
                page_size=actual_filters.page_size,
                has_next=has_more,
            )

        return CursorPaginatedResponse(items=responses, next_cursor=next_cursor, has_more=has_more)

    async def list_posts_by_source(
        self,
        db: Optional[AsyncSession],
        source_type: str,
        source_id: str,
        params: Optional[PaginationParams] = None,
        current_user: Optional[User] = None,
    ) -> PaginatedResponse[PostResponse]:
        can_view = await visibility_resolver.can_view(db, source_type, source_id, current_user)
        if not can_view:
            raise ForbiddenException("You do not have permission to view posts from this source")

        matching: List[Post] = [
            p for p in self.posts.values()
            if p.source_type == source_type and p.source_id == source_id and not p.is_deleted
        ]
        matching.sort(key=lambda p: (p.created_at, p.id), reverse=True)

        page = params.page if params else 1
        page_size = params.page_size if params else 20
        offset = (page - 1) * page_size
        items = matching[offset : offset + page_size]

        return PaginatedResponse(
            items=[self.to_response(p, current_user) for p in items],
            total=len(matching),
            page=page,
            page_size=page_size,
            has_next=offset + page_size < len(matching),
        )

    async def update_post(
        self,
        db: Optional[AsyncSession],
        post_id: str,
        post_in: PostUpdate,
        current_user: User,
    ) -> Post:
        post = await self.get_post(db, post_id, current_user)
        if post.author_id != current_user.id:
            raise ForbiddenException("You do not have permission to update this post")

        if post_in.content is not None:
            post.body = post_in.content
        if post_in.scope is not None:
            post.scope = post_in.scope
        if post_in.visibility is not None:
            post.visibility = post_in.visibility
        if post_in.location_label is not None:
            post.location_label = post_in.location_label
        if post_in.media_attachments is not None:
            post.media_attachments = post_in.media_attachments

        post.updated_at = datetime.now(timezone.utc)
        return post

    async def delete_post(
        self,
        db: Optional[AsyncSession],
        post_id: str,
        current_user: User,
    ) -> None:
        post = await self.get_post(db, post_id, current_user)
        if post.author_id != current_user.id:
            raise ForbiddenException("You do not have permission to delete this post")

        post.is_deleted = True
        post.deleted_at = datetime.now(timezone.utc)

    async def restore_post(
        self,
        db: Optional[AsyncSession],
        post_id: str,
        current_user: User,
    ) -> Post:
        post = await self.get_post(db, post_id, current_user, include_deleted=True)
        if post.author_id != current_user.id:
            raise ForbiddenException("You do not have permission to restore this post")

        post.is_deleted = False
        post.deleted_at = None
        return post

    async def react(
        self,
        db: Optional[AsyncSession],
        post_id: str,
        reaction_type: str,
        current_user: User,
    ) -> Dict[str, Any]:
        post = await self.get_post(db, post_id, current_user)
        reactions_list = self.reactions.setdefault(post_id, [])

        # Check existing reaction of this type
        existing = next(
            (r for r in reactions_list if r["user_id"] == current_user.id and r["reaction_type"] == reaction_type),
            None,
        )

        if existing:
            reactions_list.remove(existing)
            post.like_count = max(0, post.like_count - 1)
            return {"action": "removed", "reaction_type": reaction_type, "post_id": post_id}
        else:
            reactions_list.append({"user_id": current_user.id, "reaction_type": reaction_type})
            post.like_count += 1
            return {"action": "added", "reaction_type": reaction_type, "post_id": post_id}

    async def save(
        self,
        db: Optional[AsyncSession],
        post_id: str,
        current_user: User,
    ) -> Dict[str, Any]:
        await self.get_post(db, post_id, current_user)
        saved = self.saved_posts.setdefault(current_user.id, set())

        if post_id in saved:
            saved.remove(post_id)
            return {"saved": False, "post_id": post_id}
        else:
            saved.add(post_id)
            return {"saved": True, "post_id": post_id}

    def to_response(self, post: Post, current_user: Optional[User] = None) -> PostResponse:
        author_summary = None
        if post.author:
            author_summary = {
                "id": post.author.id,
                "name": getattr(post.author, "full_name", "") or getattr(post.author, "username", "Unknown"),
                "full_name": getattr(post.author, "full_name", ""),
                "username": getattr(post.author, "username", ""),
                "role": getattr(post.author, "role", ""),
                "ward_number": getattr(post.author, "ward_number", None),
            }

        body_val = post.body or post.content or ""
        return PostResponse(
            id=post.id,
            author_id=post.author_id,
            author=author_summary,
            type=post.type,
            body=body_val,
            content=body_val,
            language=post.language,
            source_type=post.source_type,
            sourceType=post.source_type,
            source_id=post.source_id,
            sourceId=post.source_id,
            status=post.status,
            scope=post.scope,
            visibility=post.visibility,
            ward_number=post.ward_number,
            location_label=post.location_label,
            is_pinned=getattr(post, "is_pinned", False),
            moderation_flags=post.moderation_flags or {},
            moderationFlags=post.moderation_flags or {},
            media_attachments=post.media_attachments or [],
            mediaAttachments=post.media_attachments or [],
            media=None,
            likeCount=post.like_count,
            commentCount=post.comment_count,
            shareCount=post.share_count,
            isLiked=False,
            isSaved=False,
            is_deleted=post.is_deleted,
            isDeleted=post.is_deleted,
            created_at=post.created_at,
            createdAt=post.created_at,
            createdAtLabel="just now",
            time_ago="just now",
            timeAgo="just now",
        )


fake_post_service = FakePostService()
