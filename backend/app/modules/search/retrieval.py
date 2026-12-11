"""Read-only RetrievalService contract for AI Q&A over visible communities and events."""

from dataclasses import dataclass
from typing import Any, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.modules.search.service import SearchService


@dataclass(frozen=True)
class RetrievedSnippet:
    id: str
    type: str  # "community" | "event"
    title: str
    snippet: str


class RetrievalService:
    """Read-only retrieval hook returning bounded, visibility-checked snippets."""

    def __init__(self, db: AsyncSession) -> None:
        self.search_service = SearchService(db)

    async def retrieve(
        self,
        query: str,
        viewer: Optional[Any] = None,
        limit: int = 5,
    ) -> List[RetrievedSnippet]:
        bounded_limit = max(1, min(limit, 10))
        res = await self.search_service.search(query=query, viewer=viewer, limit=bounded_limit)
        snippets: List[RetrievedSnippet] = []
        for item in res.items:
            if item.type in {"community", "event"}:
                snippets.append(
                    RetrievedSnippet(
                        id=item.id,
                        type=item.type,
                        title=item.title,
                        snippet=item.description[:200],
                    )
                )
            if len(snippets) >= bounded_limit:
                break
        return snippets
