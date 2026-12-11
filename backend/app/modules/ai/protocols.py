# backend/app/modules/ai/protocols.py
"""Protocols and interfaces for AI service providers.

Allows pluggable LLM backends (Gemini, Fake for testing, Claude, etc.)
adhering to a uniform contract.
"""

from typing import Any, Dict, List, Optional, Protocol, Type, TypeVar, runtime_checkable
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class ModelConfig(BaseModel):
    """Configuration options for an AI provider invocation."""
    model_name: Optional[str] = None
    temperature: float = 0.2
    max_output_tokens: int = 2048
    top_p: float = 0.95
    timeout_seconds: float = 30.0
    system_instruction: Optional[str] = None


@runtime_checkable
class AIProvider(Protocol):
    """Core interface for generative AI and multimodal services in WardWise.
    
    Implementations must handle retry logic, rate-limit backoff, timeout enforcement,
    and prompt injection mitigation.
    """

    async def generate_text(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        config: Optional[ModelConfig] = None,
    ) -> str:
        """Generate unstructured text response from a prompt."""
        ...

    async def generate_structured(
        self,
        prompt: str,
        response_schema: Type[T],
        system_instruction: Optional[str] = None,
        config: Optional[ModelConfig] = None,
    ) -> T:
        """Generate structured data parsed directly into a Pydantic schema."""
        ...

    async def extract_document_data(
        self,
        file_bytes: bytes,
        mime_type: str,
        extraction_schema: Type[T],
        instructions: Optional[str] = None,
        config: Optional[ModelConfig] = None,
    ) -> T:
        """Process multimodal document data (PDF/Image) with Devanagari OCR assistance
        and extract structured fields with confidence scores.
        """
        ...
