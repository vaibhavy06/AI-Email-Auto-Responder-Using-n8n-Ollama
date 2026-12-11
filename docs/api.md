# API Reference

Base URL: `http://localhost:8000`. Machine-to-machine endpoints (called by n8n) require header `X-API-Key: <INTERNAL_API_KEY>`.

## Auth

| Method | Path | Description |
|---|---|---|
| GET | `/api/auth/google/connect` | Returns `{auth_url}` to start OAuth |
| GET | `/api/auth/google/callback` | OAuth redirect target (302 → /settings) |
| GET | `/api/auth/status` | Connection status |
| POST | `/api/auth/disconnect` | Revoke stored tokens |

## Emails

| Method | Path | Description |
|---|---|---|
| GET | `/api/emails?search=&priority=&category=&status=&page=` | Paginated list |
| GET | `/api/emails/{id}` | Full email incl. body + classification |
| GET | `/api/emails/{id}/thread` | All messages in thread |
| POST | `/api/emails/ingest` *(internal)* | Ingest normalized email (idempotent) |
| POST | `/api/emails/sync` *(internal)* | Pull unread Gmail → ingest → AI pipeline |
| POST | `/api/emails/{id}/classify` *(internal)* | Re-run classification |

## Drafts

| Method | Path | Description |
|---|---|---|
| GET | `/api/drafts?status=&page=` | List drafts |
| GET | `/api/drafts/{id}` | Draft detail |
| POST | `/api/drafts/generate` | `{email_id}` or `{draft_id}`, optional `tone`, `length` |
| PUT | `/api/drafts/{id}` | Edit subject/body/tone |
| POST | `/api/drafts/{id}/regenerate` | Regenerate with current context |

## Approvals

| Method | Path | Description |
|---|---|---|
| GET | `/api/approvals?action=pending|approved|rejected|all` | Queue |
| POST | `/api/approvals/{draft_id}/approve` | `{action, edited_body?, edited_subject?}` → issues single-use `send_token` |
| POST | `/api/approvals/{draft_id}/reject` | Reject draft |
| POST | `/api/approvals/{draft_id}/send` | `{send_token}` — sends via Gmail; token consumed atomically |

## Analytics

| Method | Path | Description |
|---|---|---|
| GET | `/api/analytics/overview` | Dashboard stats |
| GET | `/api/analytics/categories` | Category distribution |
| GET | `/api/analytics/priority` | Priority distribution |
| GET | `/api/analytics/activity?days=` | Daily volume |
| GET | `/api/analytics/latency?days=` | Avg classification/workflow latency |

## System

| Method | Path | Description |
|---|---|---|
| GET | `/api/health` | Liveness |
| GET | `/api/system/status` | Backend/DB/Ollama/Gmail status |
| GET | `/api/ai/health` | Ollama reachability + installed models |
| GET | `/api/ai/models` | Current + available models |
| POST | `/api/system/workflow-failure` *(internal)* | n8n error reporting |
| POST | `/api/system/daily-summary` *(internal)* | Store daily summary |
| GET/PUT | `/api/settings` | User preferences & automation mode |

## Error format

```json
{ "error": "Human-readable message" }
```

Status codes: 400 validation, 401 auth, 404 not found, 409 invalid state transition, 503 Ollama down.
