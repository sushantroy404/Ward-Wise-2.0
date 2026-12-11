from typing import Optional, Tuple
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from backend.app.core.exceptions import ForbiddenException, NotFoundException
from backend.app.core.utils import format_relative_time
from backend.app.models.post import Post, PostScope, PostVisibility
from backend.app.models.reaction import Reaction
from backend.app.models.saved_post import SavedPost
from backend.app.models.user import User, UserRole
from backend.app.schemas.common import PaginatedResponse, PaginationParams
from backend.app.schemas.post import (
    FeedFilterParams,
    PostAuthorSummary,
    PostCommunityRef,
    PostCreate,
    PostMediaSchema,
    PostResponse,
    PostUpdate,
)


class PostService:
    async def create_post(
        self, db: AsyncSession, author: User, post_in: PostCreate
    ) -> Post:
        media_dict = post_in.media.model_dump() if post_in.media else {}

        db_post = Post(
            author_id=author.id,
            community_id=post_in.community_id,
            content=post_in.content,
            visibility=post_in.visibility,
            scope=post_in.scope,
            location_label=post_in.location_label or (f"{author.municipality} Ward {author.ward_number}" if author.ward_number else None),
            ward_number=post_in.ward_number or author.ward_number,
            municipality=post_in.municipality or author.municipality,
            media_type=media_dict.get("type"),
            media_url=media_dict.get("url"),
            media_alt=media_dict.get("alt"),
            media_variant=media_dict.get("variant"),
            media_category_label=media_dict.get("category_label") or media_dict.get("categoryLabel"),
            media_headline=media_dict.get("headline"),
            media_summary=media_dict.get("summary"),
        )
        db.add(db_post)
        await db.commit()
        await db.refresh(db_post)
        return db_post

    async def get_by_id(self, db: AsyncSession, post_id: str) -> Post:
        stmt = (
            select(Post)
            .options(selectinload(Post.author))
            .where(Post.id == post_id)
        )
        result = await db.execute(stmt)
        post = result.scalar_one_or_none()
        if not post:
            raise NotFoundException("Post not found")
        return post

    async def get_post(
        self, db: AsyncSession, post_id: str, current_user: Optional[User] = None
    ) -> PostResponse:
        post = await self.get_by_id(db, post_id)
        return await self.format_post(db, post, current_user)

    async def format_post(
        self, db: AsyncSession, post: Post, current_user: Optional[User] = None
    ) -> PostResponse:
        # Check if author is loaded
        if not post.author:
            author_res = await db.execute(select(User).where(User.id == post.author_id))
            author = author_res.scalar_one()
        else:
            author = post.author

        is_liked = False
        is_saved = False

        if current_user:
            # Check like
            like_stmt = select(func.count(Reaction.id)).where(
                Reaction.post_id == post.id, Reaction.user_id == current_user.id
            )
            like_res = await db.execute(like_stmt)
            is_liked = (like_res.scalar_one() or 0) > 0

            # Check saved
            saved_stmt = select(func.count(SavedPost.id)).where(
                SavedPost.post_id == post.id, SavedPost.user_id == current_user.id
            )
            saved_res = await db.execute(saved_stmt)
            is_saved = (saved_res.scalar_one() or 0) > 0

        # Construct media schema if media exists
        media = None
        if post.media_url:
            media = PostMediaSchema(
                type=post.media_type or "image",
                url=post.media_url,
                alt=post.media_alt,
                variant=post.media_variant,
                categoryLabel=post.media_category_label,
                headline=post.media_headline,
                summary=post.media_summary,
            )

        community = None
        if post.community_id:
            community = PostCommunityRef(
                id=post.community_id,
                name=f"Community {post.community_id[:8]}",
                to=f"/communities/{post.community_id}",
            )

        return PostResponse(
            id=post.id,
            author=PostAuthorSummary(
                id=author.id,
                name=author.full_name,
                avatarUrl=author.avatar_url,
                profileTo=f"/profile/{author.id}",
            ),
            community=community,
            content=post.content,
            visibility=post.visibility,
            scope=post.scope,
            locationLabel=post.location_label,
            wardNumber=post.ward_number,
            municipality=post.municipality,
            media=media,
            likeCount=post.like_count,
            commentCount=post.comment_count,
            shareCount=post.share_count,
            isLiked=is_liked,
            isSaved=is_saved,
            geminiSummary=post.gemini_summary,
            createdAt=post.created_at,
            createdAtLabel=format_relative_time(post.created_at),
        )

    async def update_post(
        self, db: AsyncSession, post_id: str, user: User, post_in: PostUpdate
    ) -> Post:
        post = await self.get_by_id(db, post_id)
        if post.author_id != user.id and user.role not in [
            UserRole.SUPER_ADMIN,
            UserRole.MUNICIPALITY_ADMIN,
        ]:
            raise ForbiddenException("You cannot edit this post")

        if post_in.content is not None:
            post.content = post_in.content
        if post_in.visibility is not None:
            post.visibility = post_in.visibility
        if post_in.scope is not None:
            post.scope = post_in.scope
        if post_in.location_label is not None:
            post.location_label = post_in.location_label
        if post_in.media is not None:
            post.media_type = post_in.media.type
            post.media_url = post_in.media.url
            post.media_alt = post_in.media.alt
            post.media_variant = post_in.media.variant
            post.media_category_label = post_in.media.categoryLabel or post_in.media.category_label
            post.media_headline = post_in.media.headline
            post.media_summary = post_in.media.summary

        await db.commit()
        await db.refresh(post)
        return post

    async def delete_post(self, db: AsyncSession, post_id: str, user: User) -> None:
        post = await self.get_by_id(db, post_id)
        if post.author_id != user.id and user.role not in [
            UserRole.SUPER_ADMIN,
            UserRole.MUNICIPALITY_ADMIN,
        ]:
            raise ForbiddenException("You cannot delete this post")

        await db.delete(post)
        await db.commit()

    async def list_global_feed(
        self, db: AsyncSession, params: FeedFilterParams, current_user: Optional[User] = None
    ) -> PaginatedResponse[PostResponse]:
        from backend.app.services.feed_service import feed_service
        return await feed_service.get_feed(db, params, current_user)

    async def list_posts_by_source(
        self,
        db: AsyncSession,
        source_type: str,
        source_id: str,
        params: PaginationParams,
        current_user: Optional[User] = None,
    ) -> PaginatedResponse[PostResponse]:
        query = select(Post).options(selectinload(Post.author))
        count_query = select(func.count(Post.id))

        if source_type == "community":
            query = query.where(Post.community_id == source_id)
            count_query = count_query.where(Post.community_id == source_id)
        elif source_type in ("author", "user"):
            query = query.where(Post.author_id == source_id)
            count_query = count_query.where(Post.author_id == source_id)
        elif source_type == "ward":
            try:
                ward_num = int(source_id)
                query = query.where(Post.ward_number == ward_num)
                count_query = count_query.where(Post.ward_number == ward_num)
            except ValueError:
                pass

        total_res = await db.execute(count_query)
        total = total_res.scalar_one() or 0

        query = (
            query.order_by(Post.created_at.desc())
            .offset((params.page - 1) * params.page_size)
            .limit(params.page_size)
        )
        result = await db.execute(query)
        posts = result.scalars().all()

        formatted = [await self.format_post(db, p, current_user) for p in posts]
        return PaginatedResponse[PostResponse](
            items=formatted,
            total=total,
            page=params.page,
            page_size=params.page_size,
            has_next=(params.page * params.page_size) < total,
        )

    async def attach_media(
        self, db: AsyncSession, post_id: str, media_data: dict, current_user: User
    ) -> PostResponse:
        post = await self.get_by_id(db, post_id)
        if post.author_id != current_user.id and current_user.role not in [
            UserRole.SUPER_ADMIN,
            UserRole.MUNICIPALITY_ADMIN,
        ]:
            raise ForbiddenException("You cannot attach media to this post")

        post.media_type = media_data.get("type", "image")
        post.media_url = media_data.get("url")
        post.media_alt = media_data.get("alt")
        post.media_variant = media_data.get("variant")
        post.media_category_label = media_data.get("category_label") or media_data.get("categoryLabel")
        post.media_headline = media_data.get("headline")
        post.media_summary = media_data.get("summary")

        await db.commit()
        await db.refresh(post)
        return await self.format_post(db, post, current_user)


post_service = PostService()
