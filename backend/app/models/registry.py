"""Central model registry for SQLAlchemy and Alembic.

Person 1 maintains this file.
When Person 2 or Person 3 creates new models, Person 1 reviews and imports
them here to guarantee a single metadata source and prevent migration divergence.
"""

from backend.app.db.base import Base
from backend.app.models.base import BaseModel
from backend.app.models.user import User, UserRole
from backend.app.models.post import Post, PostVisibility, PostScope
from backend.app.models.comment import Comment
from backend.app.models.reaction import Reaction
from backend.app.models.saved_post import SavedPost

# Planned extension imports for parallel developers:
# Person 2 (Communities / Events):
# from backend.app.models.community import Community, CommunityMember, CommunityAnnouncement
# from backend.app.models.event import Event, EventAttendee
#
# Person 3 (Notices / Hello Sarkar):
# from backend.app.models.notice import GovernmentNotice
# from backend.app.models.grievance import HelloSarkarGrievance

__all__ = [
    "Base",
    "BaseModel",
    "User",
    "UserRole",
    "Post",
    "PostVisibility",
    "PostScope",
    "Comment",
    "Reaction",
    "SavedPost",
]
