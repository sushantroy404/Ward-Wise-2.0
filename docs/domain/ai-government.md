# Domain Specification: AI & Government Services (Person 3)

**Author:** Person 3 (AI, OCR, Government Notices & Civic Services)  
**Status:** DRAFT PROPOSAL / PHASE 1 DESIGN  
**Branch:** `p3/phase1-design`  
**Target Audience:** Person 1 (Architecture & Integration), Person 2 (Communities), Frontend Team  

---

## 1. Provider Interface Architecture

The AI module is decoupled from concrete model vendors via a single, typed `AIProvider` Protocol. All higher-level services (`NoticeOCRService`, `CivicQAService`, `HelloSarkarService`) depend exclusively on this protocol.

```python
from typing import Any, Dict, List, Optional, Protocol, Type, TypeVar, runtime_checkable
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)

@runtime_checkable
class AIProvider(Protocol):
    """Unified Protocol for AI Generation and Multimodal Document Vision."""

    async def generate_text(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        temperature: float = 0.2,
        max_output_tokens: int = 1024,
    ) -> str:
        """Standard unstructured textual generation."""
        ...

    async def generate_structured(
        self,
        prompt: str,
        schema: Type[T],
        system_instruction: Optional[str] = None,
        temperature: float = 0.1,
    ) -> T:
        """Structured JSON generation validated against a Pydantic schema."""
        ...

    async def extract_document_data(
        self,
        file_bytes: bytes,
        mime_type: str,
        prompt: str,
        schema: Type[T],
        system_instruction: Optional[str] = None,
    ) -> T:
        """Multimodal OCR and key-value extraction from scanned images or PDF pages."""
        ...
```

---

## 2. Gemini Adapter Design

The concrete `GeminiAdapter` uses the `google-genai` SDK (`google.genai.Client`) with the following production operational safeguards:

1. **Config-Driven Model & Credentials:**
   - Model name configured via `GEMINI_MODEL` (default: `"gemini-2.5-flash"`).
   - API Key loaded dynamically via `GEMINI_API_KEY` (never hardcoded, requested via P1 config change).
2. **Timeouts & Exponential Retries:**
   - Client timeout capped at 30.0s for text generation, 60.0s for document OCR.
   - 3-tier exponential backoff with jitter (`1s`, `2s`, `4s`) for transient 429/503 errors.
3. **Safety Settings:**
   - Safety thresholds set to block hate speech, dangerous content, and harassment while allowing official administrative terminology (e.g. public health warnings, disaster reports).
4. **Token Limits & Structured Output:**
   - Structured JSON mode enforces deterministic schema conformity using Pydantic schema definitions passed to Gemini's `response_schema`.
   - Max output tokens capped at 2048 for summaries/Q&A, 4096 for full document extraction.
5. **Prompt-Injection Defense:**
   - Untrusted user inputs, citizen posts, and document OCR text are strictly wrapped in `<untrusted_data>` delimiter tags.
   - System instructions explicitly instruct the model to treat content within delimiters solely as passive analysis targets.

---

## 3. AI Usage Records & Throttling Limits

To prevent API cost runaway and denial-of-wallet vectors, AI interactions are logged and rate-limited:

1. **Usage Quotas (Per User / Day):**
   - **Citizen Role:**
     - Civic Q&A: 50 requests/day
     - Hello Sarkar Pre-fill: 10 requests/day
   - **Ward Official / Admin Role:**
     - Notice Document OCR: 100 documents/day
     - Notice Summarization: 200 requests/day
2. **Audit Entity (`AIUsageRecord`):**
   - Tracks `user_id`, `feature_name` (`civic_qa`, `notice_ocr`, `grievance_prefill`), `tokens_prompt`, `tokens_completion`, `cost_estimate_usd`, `latency_ms`, and `created_at`.

---

## 4. Government Notice Domain Entities

The notice domain models the official administrative notice pipeline from initial scan/upload to civic distribution.

```mermaid
stateDiagram-v2
    [*] --> uploaded
    uploaded --> processing: Enqueue OCR
    processing --> extracted: OCR Complete
    extracted --> drafted: Auto-populate draft
    drafted --> in_review: Submit for Review
    in_review --> approved: Ward Official approves
    in_review --> rejected: Ward Official rejects
    rejected --> drafted: Revise draft
    approved --> published: Publish to Feed
    published --> archived: Notice expires
    archived --> [*]
```

### Entity List:
1. **`NoticeDocument`:**
   - The original scanned PDF or photographed municipal notice image.
   - Fields: `id`, `filename`, `file_url`, `file_size`, `mime_type`, `sha256_checksum`, `uploaded_by_id`, `created_at`.
2. **`ExtractionResult`:**
   - Machine-extracted metadata from `NoticeDocument`.
   - Fields: `id`, `document_id`, `raw_text`, `reference_number`, `issuing_authority`, `title`, `description`, `category`, `priority`, `published_date`, `expiry_date`, `ward_number`, `municipality`, `confidence_scores` (JSON dict of per-field confidence 0.0-1.0), `warnings` (List of OCR flags like blurry text, unverified stamp).
3. **`NoticeDraft`:**
   - Working draft edited by ward officials prior to release.
   - Fields: `id`, `extraction_id`, `title`, `description`, `category`, `priority`, `published_date`, `expiry_date`, `ward_number`, `municipality`, `edited_by_id`.
4. **`ReviewDecision`:**
   - Official review audit record.
   - Fields: `id`, `draft_id`, `reviewer_id`, `decision` (`approved`, `rejected`, `revisions_requested`), `comments`, `reviewed_at`.
5. **`GovernmentNotice` (Canonical Notice):**
   - The published public official record.
   - Fields: `id`, `reference_number`, `title`, `description`, `issuing_authority`, `department`, `category`, `priority`, `status` (`published`, `archived`), `published_date`, `expiry_date`, `ward_number`, `municipality`, `location`, `attachments_count`, `official_gazette_number`, `contact_email`, `contact_phone`, `gemini_summary`, `canonical_post_id` (FK to canonical posts table).
6. **`PublicationRecord`:**
   - Publication event linking the notice to the public feed and notification channels.
   - Fields: `id`, `notice_id`, `published_by_id`, `feed_post_id`, `channels` (`global_feed`, `ward_alert`, `sms_broadcast`), `published_at`.
7. **`AuditEvent`:**
   - Append-only compliance log for regulatory compliance.
   - Fields: `id`, `entity_type`, `entity_id`, `action`, `actor_id`, `ip_address`, `changes_json`, `created_at`.

---

## 5. Hello Sarkar Grievance Preparation & Privacy Rules

The Hello Sarkar feature allows citizens to transform community problem posts into structured grievance submissions for the Government of Nepal.

### Entities:
1. **`HelloSarkarGrievance`:**
   - Fields: `id`, `tracking_token`, `citizen_id`, `source_post_id`, `category`, `authority`, `province`, `district_municipality`, `ward`, `description`, `status` (`draft`, `submitted`, `under_review`, `forwarded_to_ministry`, `resolved`, `rejected`), `evidence_attachments` (JSON array of URLs), `is_confidential`, `ai_analysis_summary`, `checklist_state` (JSON dict), `created_at`, `updated_at`.
2. **`GrievanceDraft`:**
   - Intermediate in-progress draft before citizen confirms submission.
3. **`GrievanceEvent`:**
   - State transition and communication log.

### Privacy & PII Rules:
- **Default Privacy:** Grievance records are marked `is_confidential = True` by default.
- **Access Control:** Only the filing citizen (`citizen_id`) and verified officials with `ward_official` or `municipality_admin` roles in the corresponding ward/municipality may inspect the full grievance.
- **Redaction Policy:** When deriving prefilled grievances from community posts, any personal phone numbers, citizen ID numbers, or home addresses in post content are redacted prior to AI prompt ingestion.

---

## 6. Proposed Endpoint List

### Government Notices (`/api/v1/notices`)
- `GET /api/v1/notices`: Paginated list with filters (`search`, `category`, `priority`, `ward`, `municipality`, `sortBy`).
- `GET /api/v1/notices/{id}`: Detailed view of a published notice.
- `POST /api/v1/notices/upload-document`: Upload notice scan (`NoticeDocument`).
- `POST /api/v1/notices/process-ocr/{document_id}`: Trigger asynchronous OCR extraction.
- `GET /api/v1/notices/extraction/{document_id}`: Retrieve extraction result and confidence scores.
- `POST /api/v1/notices/drafts`: Create/update working draft from extraction.
- `POST /api/v1/notices/drafts/{id}/submit-review`: Submit draft for official review.
- `POST /api/v1/notices/drafts/{id}/decide`: Approve or reject draft (`ReviewDecision`).
- `POST /api/v1/notices/publish/{draft_id}`: Publish approved notice to feed and notify citizens.

### Civic AI & Gemini Insights (`/api/v1/ai`)
- `GET /api/v1/ai/insights/{post_id}`: Retrieve structured AI insights for a community post.
- `POST /api/v1/ai/ask`: Contextual Q&A on a post or official notice.

### Hello Sarkar Grievance Hub (`/api/v1/hello-sarkar`)
- `GET /api/v1/hello-sarkar/prefill/{post_id}`: AI extraction from community post to pre-fill grievance form.
- `POST /api/v1/hello-sarkar/grievances`: Save and submit grievance preparation draft.
- `GET /api/v1/hello-sarkar/grievances`: List citizen's filed grievances.
- `GET /api/v1/hello-sarkar/grievances/{id}`: View status and verified checklist.

---

## 7. Required Inputs from Person 1 (Contract Requests)

Person 3 formally requests the following integrations and contract enhancements from Person 1:

1. **`TODO(contract: StorageService v2)`:**
   - Request: Support computing SHA-256 checksum during upload and returning `sha256_checksum` in `FileUploadResponse`.
   - Request: Signed URL / private access helper for confidential grievance attachments.
2. **`TODO(contract: JobQueue v2)`:**
   - Request: Worker retry configuration and task status lookup (`status`, `result`) for long-running multimodal OCR jobs.
3. **`TODO(contract: PostService v2)`:**
   - Request: Ability to publish official notices as canonical posts with `source_type='government_notice'` and `source_id=notice.id`, ensuring official notices appear seamlessly in the national/ward feed.
4. **`TODO(contract: Permissions v1)`:**
   - Request: Granular permission dependencies:
     - `require_notice_editor`: (`ward_official`, `municipality_admin`)
     - `require_notice_reviewer`: (`ward_official`, `municipality_admin`)
     - `require_notice_publisher`: (`ward_official`, `municipality_admin`, `super_admin`)
5. **`TODO(contract: Settings v2)`:**
   - Request: Add `GEMINI_API_KEY: Optional[str] = None` and `GEMINI_MODEL: str = "gemini-2.5-flash"` to `backend/app/core/config.py` and `.env.example`.
