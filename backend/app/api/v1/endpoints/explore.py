"""Explore aggregated discovery API endpoint."""

from typing import Optional
from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.dependencies import get_current_user_optional
from backend.app.db.session import get_db
from backend.app.models.user import User
from backend.app.modules.explore.schemas import ExploreResponse
from backend.app.modules.explore.service import ExploreService

router = APIRouter()


@router.get("", response_model=ExploreResponse)
async def get_explore(
    response: Response,
    ward_number: Optional[int] = Query(None, ge=1, le=35),
    limit: int = Query(5, ge=1, le=20),
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """Aggregated Explore endpoint returning trending communities, upcoming events,
    ward-suggested communities, and government notices.
    """
    response.headers["Cache-Control"] = "public, max-age=60"
    service = ExploreService(db)
    return await service.get_explore(
        viewer=current_user,
        ward_number=ward_number,
        limit=limit,
    )
