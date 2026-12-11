"""AI Limits and Quota Enforcement Service.

Enforces:
1. Global kill switch (AI_ENABLED)
2. Per-user daily quotas (tokens and requests)
3. Per-feature daily quotas (tokens and requests)
4. Atomic quota checks to prevent race condition overspend
5. Records usage telemetry via AIUsageRecord
"""

import asyncio
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, Optional, Tuple
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.config import settings
from backend.app.core.exceptions import AppException
from backend.app.modules.ai.models import AIUsageRecord
from backend.app.modules.ai.usage_schemas import AILimitsConfig, AIUsageSummary, AIUserUsageSummary


class AIQuotaExceededException(AppException):
    def __init__(self, detail: str, code: str = "AI_QUOTA_EXCEEDED"):
        super().__init__(status_code=429, detail=detail, code=code)


class AIKillSwitchException(AppException):
    def __init__(self, detail: str = "AI services are currently disabled globally", code: str = "AI_DISABLED"):
        super().__init__(status_code=503, detail=detail, code=code)


class AILimitsService:
    """Service responsible for quota enforcement, kill-switch status, and telemetry querying."""

    def __init__(self, config: Optional[AILimitsConfig] = None):
        # Configurable via shared settings or overrides
        default_enabled = getattr(settings, "AI_ENABLED", True)
        default_user_token_limit = getattr(settings, "AI_DAILY_LIMIT_PER_USER", 50000)
        default_feature_limits = getattr(settings, "AI_FEATURE_LIMITS", None)

        self.config = config or AILimitsConfig(
            ai_enabled=default_enabled,
            ai_daily_limit_per_user=default_user_token_limit,
        )
        if default_feature_limits and isinstance(default_feature_limits, dict):
            self.config.ai_feature_limits = default_feature_limits

        # In-memory lock for atomic concurrency control per user/feature
        self._lock = asyncio.Lock()

    def set_kill_switch(self, enabled: bool) -> None:
        """Dynamically toggle global AI kill switch."""
        self.config.ai_enabled = enabled

    def update_user_limit(self, daily_token_limit: int) -> None:
        """Update per-user daily token limit."""
        self.config.ai_daily_limit_per_user = daily_token_limit

    def update_feature_limits(self, feature: str, daily_token_limit: int, daily_request_limit: int) -> None:
        """Update limits for a specific feature."""
        self.config.ai_feature_limits[feature] = {
            "daily_token_limit": daily_token_limit,
            "daily_request_limit": daily_request_limit,
        }

    def _get_day_start_utc(self) -> datetime:
        now = datetime.now(timezone.utc)
        return now.replace(hour=0, minute=0, second=0, microsecond=0)

    async def check_quota(
        self,
        db: AsyncSession,
        user_id: Optional[str],
        feature: str,
        estimated_tokens: int = 0,
    ) -> None:
        """Atomically checks kill switch, per-user limits, and per-feature limits.

        Raises:
            AIKillSwitchException: If global kill switch is activated.
            AIQuotaExceededException: If user or feature quota is exceeded.
        """
        # 1. Global kill switch check
        if not self.config.ai_enabled:
            raise AIKillSwitchException("AI services are currently disabled by administrator")

        day_start = self._get_day_start_utc()

        # Atomic lock prevents simultaneous parallel requests from slipping under the quota
        async with self._lock:
            # 2. Check Feature Quota
            feat_limit = self.config.ai_feature_limits.get(feature)
            if feat_limit:
                max_feat_tokens = feat_limit.get("daily_token_limit", 200000)
                max_feat_reqs = feat_limit.get("daily_request_limit", 1000)

                feat_stmt = select(
                    func.coalesce(func.sum(AIUsageRecord.total_tokens), 0),
                    func.count(AIUsageRecord.id),
                ).where(
                    AIUsageRecord.feature == feature,
                    AIUsageRecord.created_at >= day_start,
                    AIUsageRecord.status == "success",
                )
                res = await db.execute(feat_stmt)
                feat_tokens, feat_reqs = res.one()

                if feat_tokens + estimated_tokens > max_feat_tokens:
                    raise AIQuotaExceededException(
                        f"Daily token quota exceeded for feature '{feature}' (Used: {feat_tokens}, Limit: {max_feat_tokens})"
                    )
                if feat_reqs >= max_feat_reqs:
                    raise AIQuotaExceededException(
                        f"Daily request quota exceeded for feature '{feature}' (Used: {feat_reqs}, Limit: {max_feat_reqs})"
                    )

            # 3. Check Per-User Quota
            if user_id:
                user_stmt = select(
                    func.coalesce(func.sum(AIUsageRecord.total_tokens), 0),
                    func.count(AIUsageRecord.id),
                ).where(
                    AIUsageRecord.user_id == user_id,
                    AIUsageRecord.created_at >= day_start,
                    AIUsageRecord.status == "success",
                )
                res_u = await db.execute(user_stmt)
                user_tokens, user_reqs = res_u.one()

                if user_tokens + estimated_tokens > self.config.ai_daily_limit_per_user:
                    raise AIQuotaExceededException(
                        f"Daily user token limit reached for user {user_id} (Used: {user_tokens}, Limit: {self.config.ai_daily_limit_per_user})"
                    )
                if user_reqs >= self.config.ai_daily_requests_per_user:
                    raise AIQuotaExceededException(
                        f"Daily user request limit reached for user {user_id} (Used: {user_reqs}, Limit: {self.config.ai_daily_requests_per_user})"
                    )

    async def record_usage(
        self,
        db: AsyncSession,
        user_id: Optional[str],
        feature: str,
        model: str,
        input_tokens: int,
        output_tokens: int,
        latency: float,
        status: str = "success",
        error_code: Optional[str] = None,
        request_id: Optional[str] = None,
        metadata_hash: Optional[str] = None,
    ) -> AIUsageRecord:
        """Persist an atomic usage telemetry record."""
        total_tokens = input_tokens + output_tokens
        record = AIUsageRecord(
            user_id=user_id,
            feature=feature,
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
            latency=latency,
            status=status,
            error_code=error_code,
            request_id=request_id or "",
            metadata_hash=metadata_hash,
        )
        db.add(record)
        await db.commit()
        await db.refresh(record)
        return record

    async def get_usage_summary(
        self,
        db: AsyncSession,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> AIUsageSummary:
        """Aggregate AI usage statistics for admin dashboard."""
        query = select(AIUsageRecord)
        if start_time:
            query = query.where(AIUsageRecord.created_at >= start_time)
        if end_time:
            query = query.where(AIUsageRecord.created_at <= end_time)

        result = await db.execute(query)
        records = result.scalars().all()

        total_requests = len(records)
        successful_requests = sum(1 for r in records if r.status == "success")
        failed_requests = total_requests - successful_requests
        total_input = sum(r.input_tokens for r in records)
        total_output = sum(r.output_tokens for r in records)
        total_tokens = sum(r.total_tokens for r in records)
        avg_latency = (sum(r.latency for r in records) / total_requests) if total_requests > 0 else 0.0

        by_feature: Dict[str, Dict[str, int]] = {}
        for r in records:
            if r.feature not in by_feature:
                by_feature[r.feature] = {"requests": 0, "tokens": 0}
            by_feature[r.feature]["requests"] += 1
            by_feature[r.feature]["tokens"] += r.total_tokens

        by_model: Dict[str, int] = {}
        for r in records:
            by_model[r.model] = by_model.get(r.model, 0) + 1

        return AIUsageSummary(
            total_requests=total_requests,
            successful_requests=successful_requests,
            failed_requests=failed_requests,
            total_input_tokens=total_input,
            total_output_tokens=total_output,
            total_tokens=total_tokens,
            average_latency=round(avg_latency, 3),
            by_feature=by_feature,
            by_model=by_model,
        )

    async def get_user_usage(
        self,
        db: AsyncSession,
        user_id: str,
    ) -> AIUserUsageSummary:
        """Get today's usage summary for a specific user."""
        day_start = self._get_day_start_utc()
        stmt = select(AIUsageRecord).where(
            AIUsageRecord.user_id == user_id,
            AIUsageRecord.created_at >= day_start,
            AIUsageRecord.status == "success",
        )
        res = await db.execute(stmt)
        records = res.scalars().all()

        tokens_used = sum(r.total_tokens for r in records)
        reqs_used = len(records)
        features: Dict[str, int] = {}
        for r in records:
            features[r.feature] = features.get(r.feature, 0) + 1

        return AIUserUsageSummary(
            user_id=user_id,
            daily_tokens_used=tokens_used,
            daily_token_limit=self.config.ai_daily_limit_per_user,
            daily_requests_used=reqs_used,
            daily_request_limit=self.config.ai_daily_requests_per_user,
            remaining_tokens=max(0, self.config.ai_daily_limit_per_user - tokens_used),
            remaining_requests=max(0, self.config.ai_daily_requests_per_user - reqs_used),
            features_used=features,
        )


# Global singleton instance
ai_limits_service = AILimitsService()
