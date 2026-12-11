from typing import List, Optional, Tuple
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from backend.app.core.exceptions import NotFoundException
from backend.app.models.post import Post
from backend.app.models.reaction import Reaction
from backend.app.models.saved_post import SavedPost
from backend.app.models.user import User
from backend.app.schemas.post import PostResponse
from backend.app.services.post_service import post_service


class ReactionService:
    async def toggle_post_like(
        self, db: AsyncSession, post_id: str, user: User, reaction_type: str = "like"
    ) -> Tuple[bool, int]:
        post_res = await db.execute(select(Post).where(Post.id == post_id, Post.is_deleted == False))
        post = post_res.scalar_one_or_none()
        if not post:
            raise NotFoundException("Post not found")

        stmt = select(Reaction).where(
            Reaction.post_id == post_id,
            Reaction.user_id == user.id,
            Reaction.reaction_type == reaction_type,
        )
        res = await db.execute(stmt)
        existing = res.scalar_one_or_none()

        if existing:
            await db.delete(existing)
            if reaction_type == "like" and post.like_count > 0:
                post.like_count -= 1
            is_active = False
        else:
            new_reaction = Reaction(
                post_id=post_id,
                user_id=user.id,
                reaction_type=reaction_type,
            )
            db.add(new_reaction)
            if reaction_type == "like":
                post.like_count += 1
            is_active = True

        await db.commit()
        await db.refresh(post)
        return is_active, post.like_count

    async def toggle_save_post(
        self, db: AsyncSession, post_id: str, user: User
    ) -> bool:
        post_res = await db.execute(select(Post).where(Post.id == post_id, Post.is_deleted == False))
        post = post_res.scalar_one_or_none()
        if not post:
            raise NotFoundException("Post not found")

        stmt = select(SavedPost).where(
            SavedPost.post_id == post_id, SavedPost.user_id == user.id
        )
        res = await db.execute(stmt)
        existing = res.scalar_one_or_none()

        if existing:
            await db.delete(existing)
            is_saved = False
        else:
            new_saved = SavedPost(
                post_id=post_id,
                user_id=user.id,
            )
            db.add(new_saved)
            is_saved = True

        await db.commit()
        return is_saved

    async def get_saved_posts(
        self, db: AsyncSession, user: User, page: int = 1, page_size: int = 20
    ) -> Tuple[List[PostResponse], int]:
        count_stmt = (
            select(func.count(SavedPost.id))
            .join(Post, SavedPost.post_id == Post.id)
            .where(SavedPost.user_id == user.id, Post.is_deleted == False)
        )
        count_res = await db.execute(count_stmt)
        total = count_res.scalar_one() or 0

        stmt = (
            select(Post)
            .join(SavedPost, SavedPost.post_id == Post.id)
            .options(selectinload(Post.author))
            .where(SavedPost.user_id == user.id, Post.is_deleted == False)
            .order_by(SavedPost.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await db.execute(stmt)
        posts = result.scalars().all()

        formatted_items = []
        for post in posts:
            formatted = await post_service.format_post(db, post, current_user=user)
            formatted_items.append(formatted)

        return formatted_items, total


reaction_service = ReactionService()
