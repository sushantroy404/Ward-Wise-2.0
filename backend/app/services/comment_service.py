from typing import List, Tuple
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from backend.app.core.exceptions import ForbiddenException, NotFoundException
from backend.app.core.utils import format_relative_time
from backend.app.models.comment import Comment
from backend.app.models.post import Post
from backend.app.models.user import User, UserRole
from backend.app.schemas.comment import CommentAuthorSummary, CommentCreate, CommentResponse


class CommentService:
    async def create_comment(
        self, db: AsyncSession, post_id: str, author: User, comment_in: CommentCreate
    ) -> CommentResponse:
        # Check post exists
        post_res = await db.execute(select(Post).where(Post.id == post_id))
        post = post_res.scalar_one_or_none()
        if not post:
            raise NotFoundException("Post not found")

        # Check parent if nested
        if comment_in.parent_id:
            parent_res = await db.execute(
                select(Comment).where(
                    Comment.id == comment_in.parent_id, Comment.post_id == post_id
                )
            )
            if not parent_res.scalar_one_or_none():
                raise NotFoundException("Parent comment not found")

        db_comment = Comment(
            post_id=post_id,
            author_id=author.id,
            parent_id=comment_in.parent_id,
            content=comment_in.content,
        )
        db.add(db_comment)

        # Increment post comment count
        post.comment_count += 1

        await db.commit()
        await db.refresh(db_comment)

        return CommentResponse(
            id=db_comment.id,
            postId=db_comment.post_id,
            author=CommentAuthorSummary(
                id=author.id,
                name=author.full_name,
                avatarUrl=author.avatar_url,
            ),
            content=db_comment.content,
            parentId=db_comment.parent_id,
            createdAt=db_comment.created_at,
            createdAtLabel=format_relative_time(db_comment.created_at),
        )

    async def get_comments_for_post(
        self, db: AsyncSession, post_id: str, page: int = 1, page_size: int = 20
    ) -> Tuple[List[CommentResponse], int]:
        # Count total
        count_stmt = select(func.count(Comment.id)).where(Comment.post_id == post_id)
        count_res = await db.execute(count_stmt)
        total = count_res.scalar_one() or 0

        # Query items
        stmt = (
            select(Comment)
            .options(selectinload(Comment.author))
            .where(Comment.post_id == post_id)
            .order_by(Comment.created_at.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await db.execute(stmt)
        comments = result.scalars().all()

        responses = [
            CommentResponse(
                id=c.id,
                postId=c.post_id,
                author=CommentAuthorSummary(
                    id=c.author.id,
                    name=c.author.full_name,
                    avatarUrl=c.author.avatar_url,
                ),
                content=c.content,
                parentId=c.parent_id,
                createdAt=c.created_at,
                createdAtLabel=format_relative_time(c.created_at),
            )
            for c in comments
        ]
        return responses, total

    async def delete_comment(self, db: AsyncSession, comment_id: str, user: User) -> None:
        result = await db.execute(
            select(Comment).options(selectinload(Comment.post)).where(Comment.id == comment_id)
        )
        comment = result.scalar_one_or_none()
        if not comment:
            raise NotFoundException("Comment not found")

        if comment.author_id != user.id and user.role not in [
            UserRole.SUPER_ADMIN,
            UserRole.MUNICIPALITY_ADMIN,
        ]:
            raise ForbiddenException("You cannot delete this comment")

        # Decrement post comment count
        if comment.post and comment.post.comment_count > 0:
            comment.post.comment_count -= 1

        await db.delete(comment)
        await db.commit()


comment_service = CommentService()
