from typing import List, Optional, Tuple
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from backend.app.models.post import Post, PostScope, PostVisibility
from backend.app.models.user import User
from backend.app.schemas.post import FeedFilterParams, PostResponse
from backend.app.services.post_service import post_service


class FeedService:
    async def get_feed(
        self,
        db: AsyncSession,
        current_user: Optional[User],
        filters: FeedFilterParams,
    ) -> Tuple[List[PostResponse], int]:
        query = select(Post).options(selectinload(Post.author))

        # Scope and visibility filtering
        if filters.scope == "national":
            query = query.where(Post.scope == PostScope.NATIONAL)
        elif filters.scope == "ward":
            target_ward = filters.ward_number or (current_user.ward_number if current_user else None)
            target_muni = filters.municipality or (current_user.municipality if current_user else None)
            if target_ward:
                query = query.where(Post.ward_number == target_ward)
            if target_muni:
                query = query.where(Post.municipality == target_muni)
        elif filters.scope == "community":
            if filters.community_id:
                query = query.where(Post.community_id == filters.community_id)
            else:
                query = query.where(Post.community_id.is_not(None))

        # Explicit location overrides
        if filters.ward_number and filters.scope != "ward":
            query = query.where(Post.ward_number == filters.ward_number)
        if filters.municipality and filters.scope != "ward":
            query = query.where(Post.municipality == filters.municipality)
        if filters.community_id and filters.scope != "community":
            query = query.where(Post.community_id == filters.community_id)

        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total_res = await db.execute(count_query)
        total = total_res.scalar_one() or 0

        # Pagination & ordering
        query = (
            query.order_by(Post.created_at.desc())
            .offset((filters.page - 1) * filters.page_size)
            .limit(filters.page_size)
        )
        res = await db.execute(query)
        posts = res.scalars().all()

        formatted_items = []
        for post in posts:
            formatted = await post_service.format_post(db, post, current_user=current_user)
            formatted_items.append(formatted)

        return formatted_items, total


feed_service = FeedService()
