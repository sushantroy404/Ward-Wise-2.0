"""Admin endpoints for AI usage reporting, telemetry summaries, and limits management.

Guarded by permission check: require_permission('ai.usage.read').
"""

from datetime import datetime, timezone, timedelta
from typing import Any, Callable, Dict, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.dependencies import get_current_user
from backend.app.core.exceptions import ForbiddenException
from backend.app.db.session import get_db
from backend.app.models.user import User, UserRole
from backend.app.modules.ai.limits_service import ai_limits_service, AILimitsService
from backend.app.modules.ai.usage_schemas import (
    AILimitsConfig,
    AIUsageSummary,
    AIUserUsageSummary,
)
from backend.app.schemas.common import ResponseEnvelope

router = APIRouter(prefix="/admin/ai", tags=["Admin AI Telemetry & Limits"])


def require_permission(permission_name: str) -> Callable:
    """Enforces fine-grained permission or administrative role."""

    async def checker(user: User = Depends(get_current_user)) -> User:
        # Check permissions attached to user role
        # SUPER_ADMIN and MUNICIPALITY_ADMIN hold broad administration permissions
        if user.role in {UserRole.SUPER_ADMIN, UserRole.MUNICIPALITY_ADMIN}:
            return user

        # Check explicitly configured user permissions if available
        user_perms = getattr(user, "permissions", None) or []
        if isinstance(user_perms, list) and permission_name in user_perms:
            return user

        raise ForbiddenException(f"Permission '{permission_name}' required to access this resource")

    return checker


@router.get(
    "/usage/summary",
    response_model=ResponseEnvelope[AIUsageSummary],
    summary="Get aggregated AI usage telemetry",
)
async def get_ai_usage_summary(
    start_time: Optional[datetime] = Query(None, description="Start date/time UTC"),
    end_time: Optional[datetime] = Query(None, description="End date/time UTC"),
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_permission("ai.usage.read")),
):
    """Admin dashboard endpoint returning total AI calls, tokens, latency, and breakdown."""
    summary = await ai_limits_service.get_usage_summary(db=db, start_time=start_time, end_time=end_time)
    return ResponseEnvelope(data=summary)


@router.get(
    "/usage/users/{user_id}",
    response_model=ResponseEnvelope[AIUserUsageSummary],
    summary="Get daily usage summary for a specific user",
)
async def get_user_ai_usage(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(require_permission("ai.usage.read")),
):
    """Admin endpoint to inspect a specific citizen or official's daily consumption."""
    user_summary = await ai_limits_service.get_user_usage(db=db, user_id=user_id)
    return ResponseEnvelope(data=user_summary)


@router.get(
    "/limits/config",
    response_model=ResponseEnvelope[AILimitsConfig],
    summary="Get active AI limits and kill switch status",
)
async def get_ai_limits_config(
    admin: User = Depends(require_permission("ai.usage.read")),
):
    """Retrieve current AI quotas and kill-switch status."""
    return ResponseEnvelope(data=ai_limits_service.config)


@router.post(
    "/limits/kill-switch",
    response_model=ResponseEnvelope[Dict[str, Any]],
    summary="Toggle global AI kill switch",
)
async def toggle_kill_switch(
    enabled: bool = Query(..., description="Set true to enable AI, false to disable globally"),
    admin: User = Depends(require_permission("ai.usage.read")),
):
    """Global emergency stop for all AI features."""
    ai_limits_service.set_kill_switch(enabled)
    return ResponseEnvelope(
        data={
            "ai_enabled": enabled,
            "message": f"Global AI switch set to {'ENABLED' if enabled else 'DISABLED'}",
        }
    )
