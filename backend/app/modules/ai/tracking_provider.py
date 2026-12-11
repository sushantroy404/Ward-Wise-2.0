"""Usage tracking and limits enforcement decorator for AI Providers.

Wraps any AIProvider implementation (GeminiAdapter, FakeProvider, etc.) to guarantee:
1. Every invocation passes through quota/kill-switch verification.
2. Token consumption and latencies are recorded atomically in AIUsageRecord.
3. Failures and rate limits are logged with error codes.
4. Raw user prompt/response is never saved to the database (only hashes/metadata).
"""

import hashlib
import json
import time
import uuid
from typing import Any, Dict, Optional, Type, TypeVar
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.modules.ai.protocols import AIProvider, ModelConfig
from backend.app.modules.ai.limits_service import (
    AILimitsService,
    ai_limits_service,
    AIKillSwitchException,
    AIQuotaExceededException,
)

T = TypeVar("T", bound=BaseModel)


def estimate_tokens(text: str) -> int:
    """Heuristic token estimation (~4 characters per token for English/Devanagari)."""
    if not text:
        return 0
    return max(1, len(text) // 4)


class UsageTrackingProvider:
    """Decorator wrapping an AIProvider to enforce quotas, track usage, and prevent direct raw provider calls."""

    def __init__(
        self,
        provider: AIProvider,
        db: AsyncSession,
        user_id: Optional[str] = None,
        feature: str = "general_ai",
        limits_service: Optional[AILimitsService] = None,
        request_id: Optional[str] = None,
    ):
        self._provider = provider
        self._db = db
        self.user_id = user_id
        self.feature = feature
        self.limits_service = limits_service or ai_limits_service
        self.request_id = request_id or str(uuid.uuid4())

    def _hash_metadata(self, prompt: str) -> str:
        """Secure one-way SHA-256 hash of the prompt for deduplication/tracing without storing PII."""
        return hashlib.sha256(prompt.encode("utf-8")).hexdigest()

    async def generate_text(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        config: Optional[ModelConfig] = None,
    ) -> str:
        """Enforces limits, executes generate_text, and records usage telemetry."""
        cfg = config or ModelConfig()
        model_name = cfg.model_name or getattr(self._provider, "default_model", "gemini-2.5-flash")
        est_input_tokens = estimate_tokens(prompt) + estimate_tokens(system_instruction or "")

        # 1. Quota & Kill-Switch Check
        await self.limits_service.check_quota(
            db=self._db,
            user_id=self.user_id,
            feature=self.feature,
            estimated_tokens=est_input_tokens,
        )

        start_time = time.monotonic()
        meta_hash = self._hash_metadata(prompt)
        try:
            result = await self._provider.generate_text(
                prompt=prompt,
                system_instruction=system_instruction,
                config=config,
            )
            elapsed = time.monotonic() - start_time
            out_tokens = estimate_tokens(result)

            # Record success telemetry
            await self.limits_service.record_usage(
                db=self._db,
                user_id=self.user_id,
                feature=self.feature,
                model=model_name,
                input_tokens=est_input_tokens,
                output_tokens=out_tokens,
                latency=elapsed,
                status="success",
                request_id=self.request_id,
                metadata_hash=meta_hash,
            )
            return result

        except Exception as e:
            elapsed = time.monotonic() - start_time
            err_code = type(e).__name__
            # Record failed invocation telemetry
            await self.limits_service.record_usage(
                db=self._db,
                user_id=self.user_id,
                feature=self.feature,
                model=model_name,
                input_tokens=est_input_tokens,
                output_tokens=0,
                latency=elapsed,
                status="error",
                error_code=err_code,
                request_id=self.request_id,
                metadata_hash=meta_hash,
            )
            raise e

    async def generate_structured(
        self,
        prompt: str,
        response_schema: Type[T],
        system_instruction: Optional[str] = None,
        config: Optional[ModelConfig] = None,
    ) -> T:
        """Enforces limits, executes structured generation, and records usage telemetry."""
        cfg = config or ModelConfig()
        model_name = cfg.model_name or getattr(self._provider, "default_model", "gemini-2.5-flash")
        est_input_tokens = estimate_tokens(prompt) + estimate_tokens(system_instruction or "")

        # 1. Quota & Kill-Switch Check
        await self.limits_service.check_quota(
            db=self._db,
            user_id=self.user_id,
            feature=self.feature,
            estimated_tokens=est_input_tokens,
        )

        start_time = time.monotonic()
        meta_hash = self._hash_metadata(prompt)
        try:
            result = await self._provider.generate_structured(
                prompt=prompt,
                response_schema=response_schema,
                system_instruction=system_instruction,
                config=config,
            )
            elapsed = time.monotonic() - start_time
            out_str = result.model_dump_json() if hasattr(result, "model_dump_json") else str(result)
            out_tokens = estimate_tokens(out_str)

            await self.limits_service.record_usage(
                db=self._db,
                user_id=self.user_id,
                feature=self.feature,
                model=model_name,
                input_tokens=est_input_tokens,
                output_tokens=out_tokens,
                latency=elapsed,
                status="success",
                request_id=self.request_id,
                metadata_hash=meta_hash,
            )
            return result

        except Exception as e:
            elapsed = time.monotonic() - start_time
            err_code = type(e).__name__
            await self.limits_service.record_usage(
                db=self._db,
                user_id=self.user_id,
                feature=self.feature,
                model=model_name,
                input_tokens=est_input_tokens,
                output_tokens=0,
                latency=elapsed,
                status="error",
                error_code=err_code,
                request_id=self.request_id,
                metadata_hash=meta_hash,
            )
            raise e

    async def extract_document_data(
        self,
        file_bytes: bytes,
        mime_type: str,
        extraction_schema: Type[T],
        instructions: Optional[str] = None,
        config: Optional[ModelConfig] = None,
    ) -> T:
        """Enforces limits, executes multimodal OCR extraction, and records usage telemetry."""
        cfg = config or ModelConfig()
        model_name = cfg.model_name or getattr(self._provider, "default_model", "gemini-2.5-flash")
        # Multimodal estimation: ~258 tokens per standard document image page plus instructions
        est_input_tokens = 258 + estimate_tokens(instructions or "")

        # 1. Quota & Kill-Switch Check
        await self.limits_service.check_quota(
            db=self._db,
            user_id=self.user_id,
            feature=self.feature,
            estimated_tokens=est_input_tokens,
        )

        start_time = time.monotonic()
        meta_hash = hashlib.sha256(file_bytes[:1024]).hexdigest()
        try:
            result = await self._provider.extract_document_data(
                file_bytes=file_bytes,
                mime_type=mime_type,
                extraction_schema=extraction_schema,
                instructions=instructions,
                config=config,
            )
            elapsed = time.monotonic() - start_time
            out_str = result.model_dump_json() if hasattr(result, "model_dump_json") else str(result)
            out_tokens = estimate_tokens(out_str)

            await self.limits_service.record_usage(
                db=self._db,
                user_id=self.user_id,
                feature=self.feature,
                model=model_name,
                input_tokens=est_input_tokens,
                output_tokens=out_tokens,
                latency=elapsed,
                status="success",
                request_id=self.request_id,
                metadata_hash=meta_hash,
            )
            return result

        except Exception as e:
            elapsed = time.monotonic() - start_time
            err_code = type(e).__name__
            await self.limits_service.record_usage(
                db=self._db,
                user_id=self.user_id,
                feature=self.feature,
                model=model_name,
                input_tokens=est_input_tokens,
                output_tokens=0,
                latency=elapsed,
                status="error",
                error_code=err_code,
                request_id=self.request_id,
                metadata_hash=meta_hash,
            )
            raise e
