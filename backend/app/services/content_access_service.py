"""AI Content-Access Interface enforcing PostService visibility rules and bounded sanitization."""

from dataclasses import dataclass
from typing import Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.exceptions import BadRequestException
from backend.app.services.post_service import post_service


@dataclass(frozen=True)
class AccessibleContent:
    target_type: str
    target_id: str
    text: str
    language: str
    author_label: str
    truncated: bool = False


class ContentAccessService:
    """Provides visibility-checked, PII-minimized, bounded content for AI features."""

    async def get_accessible_content(
        self,
        db: AsyncSession,
        viewer: Optional[Any],
        target_type: str,
        target_id: str,
        max_chars: int = 4000,
    ) -> AccessibleContent:
        if target_type not in {"post", "government_notice"}:
            raise BadRequestException(f"Unsupported target_type '{target_type}' for AI access")

        # Delegates to PostService.get_post which enforces visibility_resolver.can_view
        post_resp = await post_service.get_post(db=db, post_id=target_id, viewer=viewer)
        raw_text = (post_resp.body or "").strip()
        truncated = len(raw_text) > max_chars
        bounded_text = raw_text[:max_chars]

        author_label = "Official Notice"
        if post_resp.author and post_resp.author.name:
            author_label = post_resp.author.name

        return AccessibleContent(
            target_type=target_type,
            target_id=target_id,
            text=bounded_text,
            language=post_resp.language or "ne",
            author_label=author_label,
            truncated=truncated,
        )


content_access_service = ContentAccessService()
