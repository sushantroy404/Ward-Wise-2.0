# backend/app/modules/notices/__init__.py
"""Government Notices and Civic Grievance Module for WardWise.

Contains domain models, validation schemas, review workflows, and services.
Models in this module are UNREGISTERED pending Person 1 database migration review.
TODO(contract: Registry v1)
"""

from backend.app.modules.notices.schemas import (
    GovernmentNoticeCreate,
    GovernmentNoticeUpdate,
    GovernmentNoticeResponse,
    NoticeDocumentUploadResponse,
    NoticeReviewRequest,
    NoticeReviewResponse,
    GrievanceCreateRequest,
    GrievanceResponse,
)

__all__ = [
    "GovernmentNoticeCreate",
    "GovernmentNoticeUpdate",
    "GovernmentNoticeResponse",
    "NoticeDocumentUploadResponse",
    "NoticeReviewRequest",
    "NoticeReviewResponse",
    "GrievanceCreateRequest",
    "GrievanceResponse",
]
