"""Hello Sarkar Grievance Preparation Workflow API (never auto-submits externally)."""

import re
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.dependencies import get_current_user
from backend.app.core.exceptions import BadRequestException, ForbiddenException, NotFoundException
from backend.app.db.session import get_db
from backend.app.models.user import User
from backend.app.modules.grievances.models import Grievance, GrievanceEvent, GrievanceStatus
from backend.app.services.storage_service import storage_policy_registry

router = APIRouter()

_PHONE_RE = re.compile(r"(\+?\d[\d\-\s]{7,}\d)")
_EMAIL_RE = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")


def _strip_pii(text: str) -> str:
    text = _PHONE_RE.sub("[REDACTED_PHONE]", text)
    text = _EMAIL_RE.sub("[REDACTED_EMAIL]", text)
    return text


async def grievance_attachment_auth_check(actor: Any, record: Optional[Any] = None) -> bool:
    if actor is None:
        return False
    if record is None:
        return True
    return str(getattr(actor, "id", "")) == str(getattr(record, "owner_id", ""))


def register_grievance_storage_policy() -> None:
    storage_policy_registry.register(
        purpose="grievance_attachment",
        allowed_mimes={"application/pdf", "image/png", "image/jpeg"},
        max_size_bytes=10 * 1024 * 1024,
        auth_check=grievance_attachment_auth_check,
    )


class GrievanceCreate(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    description: str = Field(min_length=5)
    category: str = "general"
    authority: str = "Municipality Office"
    ward_number: Optional[int] = None
    desired_outcome: Optional[str] = None


class GrievanceUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    authority: Optional[str] = None
    ward_number: Optional[int] = None
    desired_outcome: Optional[str] = None
    status_notes: Optional[str] = None


class AISuggestRequest(BaseModel):
    opt_in: bool = False
    include_contact: bool = False


class SubmitMarkRequest(BaseModel):
    reference_number: str = Field(min_length=1, max_length=100)


async def _get_owned_grievance(db: AsyncSession, grievance_id: str, user: User) -> Grievance:
    res = await db.execute(
        select(Grievance).where(Grievance.id == grievance_id, Grievance.is_deleted == False)
    )
    g = res.scalar_one_or_none()
    if not g:
        raise NotFoundException("Grievance not found")
    if g.owner_id != user.id:
        raise ForbiddenException("Only the grievance owner can access this record")
    return g


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_grievance_draft(
    payload: GrievanceCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    g = Grievance(
        owner_id=current_user.id,
        title=payload.title,
        description=payload.description,
        category=payload.category,
        authority=payload.authority,
        ward_number=payload.ward_number,
        desired_outcome=payload.desired_outcome,
        status=GrievanceStatus.DRAFT,
    )
    db.add(g)
    await db.flush()
    db.add(GrievanceEvent(grievance_id=g.id, actor_id=current_user.id, action="grievance.created"))
    await db.flush()
    return g


@router.get("/{grievance_id}")
async def get_grievance(
    grievance_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await _get_owned_grievance(db, grievance_id, current_user)


@router.put("/{grievance_id}")
async def update_grievance(
    grievance_id: str,
    payload: GrievanceUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    g = await _get_owned_grievance(db, grievance_id, current_user)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(g, k, v)
    db.add(GrievanceEvent(grievance_id=g.id, actor_id=current_user.id, action="grievance.updated"))
    await db.flush()
    return g


@router.get("/{grievance_id}/export")
async def export_grievance_text(
    grievance_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    g = await _get_owned_grievance(db, grievance_id, current_user)
    g.status = GrievanceStatus.EXPORTED
    db.add(GrievanceEvent(grievance_id=g.id, actor_id=current_user.id, action="grievance.exported"))
    await db.flush()
    formatted = (
        f"Subject: {g.title}\n"
        f"To: {g.authority} (Ward {g.ward_number or 'N/A'})\n"
        f"Category: {g.category}\n\n"
        f"{g.description}\n\n"
        f"Desired Outcome: {g.desired_outcome or 'Prompt resolution'}\n"
    )
    return {"grievance_id": g.id, "format": "text", "document": formatted}


@router.post("/{grievance_id}/ai-suggest")
async def ai_suggest_wording(
    grievance_id: str,
    payload: AISuggestRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not payload.opt_in:
        raise BadRequestException("Explicit opt_in=true is required for AI wording suggestions")
    g = await _get_owned_grievance(db, grievance_id, current_user)
    sanitized_desc = g.description if payload.include_contact else _strip_pii(g.description)
    suggested = f"[Formal Draft] {sanitized_desc}"
    db.add(GrievanceEvent(grievance_id=g.id, actor_id=current_user.id, action="grievance.ai_suggested"))
    await db.flush()
    return {
        "original": g.description,
        "sanitized_input": sanitized_desc,
        "suggested_wording": suggested,
        "requires_manual_acceptance": True,
    }


@router.post("/{grievance_id}/mark-submitted")
async def mark_submitted_by_user(
    grievance_id: str,
    payload: SubmitMarkRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    g = await _get_owned_grievance(db, grievance_id, current_user)
    g.status = GrievanceStatus.SUBMITTED_BY_USER
    g.reference_number = payload.reference_number
    db.add(GrievanceEvent(grievance_id=g.id, actor_id=current_user.id, action="grievance.marked_submitted"))
    await db.flush()
    return g


@router.delete("/{grievance_id}")
async def delete_grievance(
    grievance_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    g = await _get_owned_grievance(db, grievance_id, current_user)
    g.is_deleted = True
    db.add(GrievanceEvent(grievance_id=g.id, actor_id=current_user.id, action="grievance.deleted"))
    await db.flush()
    return {"status": "deleted", "grievance_id": g.id}
