# Architecture

## Component responsibilities

| Component | Responsibility |
|---|---|
| Gmail API (Google) | OAuth 2.0 auth, message/thread retrieval, sending replies |
| n8n | Workflow orchestration only — triggers, routing, retries. No business logic. |
| FastAPI backend | All business logic: ingestion, AI pipeline, drafts, approvals, audit |
| Ollama | Local LLM inference (classification, response generation, embeddings) |
| SQLite/Postgres | Application state, deduplication, audit trail |
| React dashboard | Human review, approval, configuration, analytics |

## Data flow

```mermaid
flowchart TD
    G[Gmail] -->|new message| N[n8n Email Monitor]
    N -->|POST /api/emails/ingest| F[FastAPI Backend]
    F --> DB[(Database)]
    F -->|classify| O[Ollama LLM]
    F -->|thread + semantic context| C[Context/Memory Service]
    F -->|generate + validate| D[Draft + Approval Queue]
    D --> UI[React Dashboard]
    UI -->|approve/reject/edit| F
    F -->|approved send request| N2[n8n Send Workflow]
    N2 -->|POST /api/drafts/:id/send| F
    F -->|Gmail send| G
    F --> AUD[(Audit Log)]
```

## Key design decisions

- **Idempotent ingestion**: Gmail `message_id` is a unique DB constraint; re-delivery is a no-op.
- **Idempotent sending**: approvals are single-use state transitions guarded by DB transactions; a draft in `SENT`/`SENDING` state cannot be re-sent.
- **Prompt-injection defense**: email bodies are wrapped in explicit `<email_content>` delimiters and labeled untrusted; the classifier/generator prompts forbid following embedded instructions. Only the approval workflow can trigger sending.
- **Human-in-the-loop**: default mode `approval_required`; auto-send is opt-in with allowlists, daily limits, and a kill switch.
- **Local-only inference**: all LLM calls go through `ollama_service.py`; there is no cloud fallback path.

## API surface

See `docs/api.md`. All mutating endpoints require either the internal API key (n8n) or an authenticated session token.
