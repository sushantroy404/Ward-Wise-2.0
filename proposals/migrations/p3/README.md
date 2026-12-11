# Person 3 Migration Proposals: Notices & Civic Extraction Architecture

> **Author:** Person 3 (AI, OCR, Notices & Extraction Domain Logic)  
> **Status:** PROPOSED MIGRATION BLUEPRINT  
> **Target Reviewer:** Person 1 (Database & Integration Owner)

---

## 1. Domain Entities & Target Tables

Person 3 proposes the following 7 tables to store official government notice lifecycles and audit trails:

1. **`notice_documents`:**
   - Stores raw uploaded document files (PDF scans, photos) with SHA-256 deduplication checksums.
   - Soft-deletable.

2. **`extraction_results`:**
   - Raw and structured OCR/LLM extraction payload from `notice_documents`.
   - Records extracted key-values, per-field confidence scores, and OCR/LLM warnings.

3. **`notice_drafts`:**
   - Editable staging workspace where municipal officers review and refine extracted metadata before submitting for editorial decision.

4. **`notice_review_decisions`:**
   - Formal audit trail of approval, rejection, or revision requests by authorized reviewers.

5. **`government_notices`:**
   - Canonical, published public notice entity.
   - Contains bilingual title/summary, issuing authority, ward/municipality scope, BS and AD publication/deadline dates.
   - References `canonical_post_id` for feed publication integration.

6. **`notice_publication_records`:**
   - Tracking record for multi-channel broadcasts (global feed, push notifications, SMS alerts).

7. **`notice_audit_events`:**
   - Append-only compliance log for regulatory compliance and administrative tracking.

---

## 2. Integration Sequencing with Person 1

1. **Non-Intrusive Migration Proposal:**
   - The concrete migration DDL is staged in `proposals/migrations/p3/001_notices_schema_proposal.py`.
   - It revises `e2b5887464d5` (the current canonical social core head).
2. **Registry Policy:**
   - Notice domain ORM models in `backend/app/modules/notices/models.py` inherit from `backend.app.models.base.BaseModel` but remain unregistered in `backend/app/models/registry.py` until Person 1 sequences and approves the migration.
