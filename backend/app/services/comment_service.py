from datetime import datetime, timezone
from typing import List, Optional, Tuple
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from backend.app.core.exceptions import BadRequestException, ForbiddenException, NotFoundException
from backend.app.core.utils import format_relative_time
from backend.app.models.comment import Comment
from backend.app.models.post import Post
from backend.app.models.user import User, UserRole
from backend.app.schemas.comment import CommentAuthorSummary, CommentCreate, CommentResponse

MAX_COMMENT_DEPTH = 5


class CommentService:
    async def create_comment(
        self, db: AsyncSession, post_id: str, author: User, comment_in: CommentCreate
    ) -> CommentResponse:
        # Check post exists and is not soft deleted
        post_res = await db.execute(
            select(Post).where(Post.id == post_id, Post.is_deleted == False)
        )
        post = post_res.scalar_one_or_none()
        if not post:
            raise NotFoundException("Post not found")

        depth = 0
        # Check parent if nested
        if comment_in.parent_id:
            parent_res = await db.execute(
                select(Comment).where(
                    Comment.id == comment_in.parent_id,
                    Comment.post_id == post_id,
                    Comment.is_deleted == False,
                )
            )
            parent = parent_res.scalar_one_or_none()
            if not parent:
                raise NotFoundException("Parent comment not found")

            depth = parent.depth + 1
            if depth > MAX_COMMENT_DEPTH:
                raise BadRequestException(f"Maximum comment nesting depth ({MAX_COMMENT_DEPTH}) reached")

        db_comment = Comment(
            post_id=post_id,
            author_id=author.id,
            parent_id=comment_in.parent_id,
            depth=depth,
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
            depth=db_comment.depth,
            isDeleted=db_comment.is_deleted,
            createdAt=db_comment.created_at,
            createdAtLabel=format_relative_time(db_comment.created_at),
        )

    async def get_comments_for_post(
        self, db: AsyncSession, post_id: str, page: int = 1, page_size: int = 50
    ) -> Tuple[List[CommentResponse], int]:
        # Count non-deleted comments
        count_stmt = select(func.count(Comment.id)).where(
            Comment.post_id == post_id, Comment.is_deleted == False
        )
        count_res = await db.execute(count_stmt)
        total = count_res.scalar_one() or 0

        # Query all comments for post
        stmt = (
            select(Comment)
            .options(selectinload(Comment.author))
            .where(Comment.post_id == post_id, Comment.is_deleted == False)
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
                depth=c.depth,
                isDeleted=c.is_deleted,
                createdAt=c.created_at,
                createdAtLabel=format_relative_time(c.created_at),
            )
            for c in comments
        ]
        return responses, total

    async def delete_comment(self, db: AsyncSession, comment_id: str, user: User) -> None:
        result = await db.execute(select(Comment).where(Comment.id == comment_id))
        comment = result.scalar_one_or_none()
        if not comment:
            raise NotFoundException("Comment not found")

        if comment.author_id != user.id and user.role not in [
            UserRole.SUPER_ADMIN,
            UserRole.MUNICIPALITY_ADMIN,
        ]:
            raise ForbiddenException("You cannot delete this comment")

        # Soft delete comment
        comment.is_deleted = True
        comment.deleted_at = datetime.now(timezone.utc)
        comment.content = "[Comment deleted by user]"

        # Decrement post comment count
        post_res = await db.execute(select(Post).where(Post.id == comment.post_id))
        post = post_res.scalar_one_or_none()
        if post and post.comment_count > 0:
            post.comment_count -= 1

        await db.commit()


comment_service = CommentService()
