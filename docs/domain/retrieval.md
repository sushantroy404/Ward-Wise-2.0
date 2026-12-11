# AI Q&A Context Retrieval Hooks Contract (Phase 9)

**Owner:** Person 2 (Communities & Engagement)  
**Consumer / Co-Owner:** Person 3 (AI & Government Services)  
**Status:** Approved & Verified Contract

---

## 1. Context & Scope Boundaries

In WardWise's 3-developer architecture:
- **Person 3** owns the AI Assistant, RAG ingestion/retrieval pipeline, LLM prompt engineering, Gemini API integrations, and civic service query synthesis.
- **Person 2** owns Communities, Memberships, Events, RSVPs, Explore, Search, and Notifications.
- **Person 1** owns Core Authentication, User profiles, Posts infrastructure, and Central Routing.

### Architectural Boundary Rules
1. **Strictly Read-Only:** Person 2 exposes deterministic, read-only search hooks (`RetrievalServiceProtocol`) over communities and events.
2. **Zero Gemini / LLM Invocations:** Person 2 does NOT make any Gemini API calls, embeddings calls, or LLM synthesis. Context formatting and prompt assembly remain exclusively with Person 3.
3. **Strict Visibility Enforcement:** Private or restricted community/event records must never leak to unauthorized viewers in AI context responses.
4. **Context & Token Safety:** To protect downstream LLM prompts from token exhaustion and context pollution, all queries are bounded by `MAX_RETRIEVAL_LIMIT = 20` and `MAX_SNIPPET_LENGTH = 300` characters.

```
┌─────────────────────────────────────────────────────────────┐
│          Person 3: AI Assistant & Q&A RAG Pipeline          │
│              (Gemini 1.5 Flash / Civic Synthesis)           │
└──────────────────────────────┬──────────────────────────────┘
                               │
                Calls RetrievalServiceProtocol
                (query, viewer, province, category, limit)
                               │
                               ▼
┌─────────────────────────────────────────────────────────────┐
│          Person 2: Read-Only RetrievalService               │
│               (app.services.retrieval)                      │
├──────────────────────────────┬──────────────────────────────┤
│      search_communities      │        search_events         │
│  - Public (all viewers)      │  - Public (all viewers)      │
│  - Restricted (auth users)   │  - Restricted (auth users)   │
│  - Private (active members/  │  - Private (organizer, host  │
│    admins/moderators)        │    community member, RSVP    │
│  - Archived excluded         │    attendee, admin/mod)      │
│                              │  - Cancelled excluded        │
└──────────────────────────────┴──────────────────────────────┘
```

---

## 2. Contract Definition (`RetrievalServiceProtocol`)

Both the contract interface and test stub are available via `app.services.retrieval` or `app.services.p2_contracts`.

```python
from typing import Any, Protocol, runtime_checkable
from dataclasses import dataclass, field
from app.services.p2_contracts import AuthenticatedUser

@dataclass(slots=True)
class RetrievalItemDTO:
    id: str
    title: str
    snippet: str
    entity_type: str  # "community" | "event"
    url: str
    location_label: str | None = None
    category: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

@runtime_checkable
class RetrievalServiceProtocol(Protocol):
    def search_communities(
        self,
        query: str,
        *,
        viewer: AuthenticatedUser | None = None,
        province: str | None = None,
        category: str | None = None,
        limit: int = 5,
    ) -> list[RetrievalItemDTO]: ...

    def search_events(
        self,
        query: str,
        *,
        viewer: AuthenticatedUser | None = None,
        province: str | None = None,
        category: str | None = None,
        limit: int = 5,
    ) -> list[RetrievalItemDTO]: ...

    def search_all(
        self,
        query: str,
        *,
        viewer: AuthenticatedUser | None = None,
        province: str | None = None,
        category: str | None = None,
        limit_per_domain: int = 5,
    ) -> list[RetrievalItemDTO]: ...
```

---

## 3. Visibility & Authorization Rules

The retrieval service strictly isolates sensitive records:

| Entity Type | Visibility / Access Type | Anonymous Viewer (`None`) | Authenticated Citizen | Active Member / Organizer / RSVP | Admin / Moderator |
|---|---|:---:|:---:|:---:|:---:|
| **Community** | `public` | Visible | Visible | Visible | Visible |
| **Community** | `restricted` | **Hidden** | Visible | Visible | Visible |
| **Community** | `private` | **Hidden** | **Hidden** | Visible (`status in ('joined', 'active')`) | Visible |
| **Community** | `is_archived=True` | **Hidden** | **Hidden** | **Hidden** | **Hidden** |
| **Event** | `public` | Visible | Visible | Visible | Visible |
| **Event** | `restricted` | **Hidden** | Visible | Visible | Visible |
| **Event** | `private` | **Hidden** | **Hidden** | Visible (if Organizer, Host Community Member, or RSVP `going`/`interested`) | Visible |
| **Event** | `status='cancelled'` | **Hidden** | **Hidden** | **Hidden** | **Hidden** |

---

## 4. Query Normalization & Token Bounding

1. **Nepali & English Normalization:**
   Queries undergo Unicode NFC normalization (`unicodedata.normalize("NFC", query.strip())`) to ensure Devanagari matras, halants, and composite characters match accurately.
2. **Short-Query Protection:**
   Queries with length $< 2$ characters immediately return `[]`, preventing empty wildcard scans that pollute context windows.
3. **Limit Bounding:**
   `limit = max(1, min(limit, MAX_RETRIEVAL_LIMIT))` caps results to at most **20** items per query regardless of client input.
4. **Snippet Bounding:**
   Snippets are cleanly truncated at $\le 300$ characters with a trailing ellipsis (`...`), preserving concise context for downstream prompt injection.

---

## 5. Person 3 Integration Guide

Person 3's AI assistant routes or RAG workers can consume the retrieval hooks via FastAPI dependency injection or direct instantiation:

```python
from fastapi import APIRouter, Depends
from app.services.retrieval import RetrievalServiceProtocol, get_retrieval_service
from app.services.p2_contracts import AuthenticatedUser, get_optional_user

router = APIRouter(prefix="/ai", tags=["AI Q&A"])

@router.post("/query")
def ask_civic_ai(
    prompt: str,
    viewer: AuthenticatedUser | None = Depends(get_optional_user),
    retrieval: RetrievalServiceProtocol = Depends(get_retrieval_service),
):
    # Retrieve verified facts from Communities and Events visible to viewer
    context_items = retrieval.search_all(prompt, viewer=viewer, limit_per_domain=3)

    # Format context for Gemini prompt synthesis (Person 3 AI domain)
    context_text = "\n".join([f"- [{item.entity_type.upper()}] {item.title}: {item.snippet} (URL: {item.url})" for item in context_items])

    # Send to Gemini ...
    ...
```

For unit tests without a database, Person 3 can utilize `StubRetrievalService`:
```python
from app.services.p2_contracts import StubRetrievalService, RetrievalItemDTO

stub_retrieval = StubRetrievalService()
stub_retrieval.seed_communities([...])
stub_retrieval.seed_events([...])
```
