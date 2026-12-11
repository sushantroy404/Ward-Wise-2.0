from fastapi import APIRouter
from backend.app.api.v1.endpoints import (
    auth,
    comments,
    feed,
    posts,
    reactions,
    saved_posts,
    storage,
    users,
)

api_router = APIRouter()

# Core Endpoints (Person 1)
api_router.include_router(auth.router, prefix="/auth", tags=["Auth"])
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(posts.router, prefix="/posts", tags=["Posts"])
api_router.include_router(feed.router, prefix="/feed", tags=["Feed"])
api_router.include_router(comments.router, prefix="", tags=["Comments"])
api_router.include_router(reactions.router, prefix="", tags=["Reactions"])
api_router.include_router(saved_posts.router, prefix="/saved-posts", tags=["Saved Posts"])
api_router.include_router(storage.router, prefix="/storage", tags=["Storage"])

# Person 2 (Communities / Events Integration Hooks):
# from backend.app.api.v1.endpoints import communities, events
# api_router.include_router(communities.router, prefix="/communities", tags=["Communities"])
# api_router.include_router(events.router, prefix="/events", tags=["Events"])

# Person 3 (Government Notices & AI Integration Hooks):
# from backend.app.api.v1.endpoints import notices, ai, grievances
# api_router.include_router(notices.router, prefix="/notices", tags=["Government Notices"])
# api_router.include_router(ai.router, prefix="/ai", tags=["Gemini AI"])
# api_router.include_router(grievances.router, prefix="/hello-sarkar", tags=["Hello Sarkar"])
