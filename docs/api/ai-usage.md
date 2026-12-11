# AI Usage Tracking and Limits API Specification (Phase 4)

> **Owner:** Person 3 (AI & Notice Pipeline)  
> **Module:** `backend.app.modules.ai.api`  
> **Prefix:** `/admin/ai`  
> **Auth:** Bearer JWT required. Access guarded by `require_permission('ai.usage.read')` (or `SUPER_ADMIN`/`MUNICIPALITY_ADMIN`).

---

## 1. Architectural Overview

To ensure civic privacy, security, and predictability across WardWise LLM features, features never call the AI provider directly. Instead, all invocations pass through the `UsageTrackingProvider` decorator.

```mermaid
sequenceDiagram
    participant Feature as Ward Feature (e.g. Notice OCR)
    participant Wrapper as UsageTrackingProvider
    participant Limits as AILimitsService
    participant LLM as GeminiProvider / Model
    participant DB as AIUsageRecord (PostgreSQL/SQLite)

    Feature->>Wrapper: generate_text() / generate_structured()
    Wrapper->>Limits: check_quota(user_id, feature, estimated_tokens)
    alt Kill switch active or Quota exceeded
        Limits-->>Wrapper: 503 AIKillSwitchException / 429 AIQuotaExceededException
        Wrapper-->>Feature: Raise exception immediately
    else Quotas available
        Limits-->>Wrapper: Quota reserved / OK
        Wrapper->>LLM: Execute with retry & timeout
        alt Call succeeds
            LLM-->>Wrapper: Generated output
            Wrapper->>Limits: record_usage(status='success', tokens, latency, metadata_hash)
            Limits->>DB: Insert AIUsageRecord
            Wrapper-->>Feature: Result
        else Call fails
            LLM-->>Wrapper: Error (e.g. Timeout / 500)
            Wrapper->>Limits: record_usage(status='error', error_code, latency, metadata_hash)
            Limits->>DB: Insert AIUsageRecord
            Wrapper-->>Feature: Re-raise error
        end
    end
```

### Privacy & Zero-PII Guarantee
- **No Raw Prompts/Responses**: Raw citizen prompts, grievance texts, and LLM generated responses are **never** persisted to `ai_usage_records`.
- **One-Way Metadata Hashing**: Queries are tracked using `SHA-256(prompt)` as a `metadata_hash` for deduplication and token debugging without compromising citizen privacy.

---

## 2. Shared Configuration Settings

The limits service supports server settings with defaults:
- `AI_ENABLED` (bool, default `true`): Global operational status.
- `AI_DAILY_LIMIT_PER_USER` (int, default `50000`): Maximum tokens per user per day across all features.
- `AI_FEATURE_LIMITS` (dict): Per-feature token and request quotas.
  - `notice_ocr`: 200,000 tokens / 500 requests per day.
  - `civic_qa`: 100,000 tokens / 1,000 requests per day.
  - `grievance_classification`: 50,000 tokens / 500 requests per day.
  - `insights`: 150,000 tokens / 200 requests per day.

---

## 3. Endpoints

### 3.1 Get Aggregated AI Usage Summary
- **Method:** `GET /admin/ai/usage/summary`
- **Permissions:** `ai.usage.read`
- **Query Parameters:**
  - `start_time` (optional ISO datetime): Filter starting UTC.
  - `end_time` (optional ISO datetime): Filter ending UTC.
- **Response (`ResponseEnvelope[AIUsageSummary]`):**
```json
{
  "data": {
    "total_requests": 1420,
    "successful_requests": 1405,
    "failed_requests": 15,
    "total_input_tokens": 580210,
    "total_output_tokens": 194300,
    "total_tokens": 774510,
    "average_latency": 1.412,
    "by_feature": {
      "notice_ocr": {
        "requests": 420,
        "tokens": 450000
      },
      "civic_qa": {
        "requests": 1000,
        "tokens": 324510
      }
    },
    "by_model": {
      "gemini-2.5-flash": 1420
    }
  }
}
```

### 3.2 Get User Daily AI Usage
- **Method:** `GET /admin/ai/usage/users/{user_id}`
- **Permissions:** `ai.usage.read`
- **Response (`ResponseEnvelope[AIUserUsageSummary]`):**
```json
{
  "data": {
    "user_id": "4c8e4bdf-39bc-4716-a28e-176a29ff7001",
    "daily_tokens_used": 12400,
    "daily_token_limit": 50000,
    "daily_requests_used": 14,
    "daily_request_limit": 100,
    "remaining_tokens": 37600,
    "remaining_requests": 86,
    "features_used": {
      "civic_qa": 12,
      "notice_ocr": 2
    }
  }
}
```

### 3.3 Get AI Limits Configuration
- **Method:** `GET /admin/ai/limits/config`
- **Permissions:** `ai.usage.read`
- **Response (`ResponseEnvelope[AILimitsConfig]`):**
```json
{
  "data": {
    "ai_enabled": true,
    "ai_daily_limit_per_user": 50000,
    "ai_daily_requests_per_user": 100,
    "ai_feature_limits": {
      "notice_ocr": {
        "daily_token_limit": 200000,
        "daily_request_limit": 500
      },
      "civic_qa": {
        "daily_token_limit": 100000,
        "daily_request_limit": 1000
      }
    }
  }
}
```

### 3.4 Toggle Global Kill Switch
- **Method:** `POST /admin/ai/limits/kill-switch?enabled=false`
- **Permissions:** `ai.usage.read`
- **Response:**
```json
{
  "data": {
    "ai_enabled": false,
    "message": "Global AI switch set to DISABLED"
  }
}
```

---

## 4. Error Responses

- `403 Forbidden`: `{"detail": "Permission 'ai.usage.read' required to access this resource", "code": "FORBIDDEN"}`
- `429 Too Many Requests`: `{"detail": "Daily token quota exceeded for feature 'civic_qa' (Used: 100500, Limit: 100000)", "code": "AI_QUOTA_EXCEEDED"}`
- `503 Service Unavailable`: `{"detail": "AI services are currently disabled by administrator", "code": "AI_DISABLED"}`
