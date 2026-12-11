# Parallel Development & Integration Guidelines

> **Owner:** Person 1 (Core Backend & Integration Owner)  
> **Applicable to:** Person 2 (Communities/Engagement), Person 3 (AI/Government Services)

---

## 1. Golden Rules of Isolation

1. **Branch Isolation:** Each developer must work in their own dedicated feature branch (`p2/<topic>`, `p3/<topic>`). Never commit directly to `main` or another developer's branch.
2. **Central Registry Ownership:**
   - Person 1 owns `backend/app/main.py`, `backend/app/api/v1/api.py`, `backend/app/models/registry.py`, `backend/migrations/`, and `backend/app/core/`.
   - Do NOT edit shared foundational files directly. Submit a **Shared-File Change Request** to Person 1.
3. **Dedicated Sub-packages:**
   - **Person 2** writes models in `backend/app/models/community.py` / `backend/app/models/event.py` and routers in `backend/app/api/v1/endpoints/communities.py` / `events.py`.
   - **Person 3** writes models in `backend/app/models/notice.py` / `backend/app/models/grievance.py` and routers in `backend/app/api/v1/endpoints/notices.py` / `ai.py`.

---

## 2. Migration Protocol (Single Alembic Head)

To avoid branched Alembic heads and DB divergence:
1. Person 1 generates and maintains the migration chain in `backend/migrations/versions/`.
2. When Person 2 or Person 3 creates new SQLAlchemy models:
   - Ensure your models inherit from `backend.app.db.base.Base`.
   - Submit a model definition and migration proposal to Person 1.
   - Person 1 registers the model into `backend/app/models/registry.py` and generates a single serialized Alembic revision.
3. Never delete, rename, or rewrite existing migration revisions.

---

## 3. Router Integration Protocol

When Person 2 or 3 is ready to register a new router:
1. Define your `APIRouter(prefix="/...", tags=["..."])` in your endpoint file.
2. Request Person 1 to include your router in `backend/app/api/v1/api.py`.
3. Person 1 mounts the router, verifies test execution, and ensures consistent error response formats.
