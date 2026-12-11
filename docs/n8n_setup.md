# n8n Setup

## Install

- Docker (recommended): included in `docker-compose.yml` → http://localhost:5678
- Local: `npx n8n` or https://n8n.io

## Configure

1. Open n8n, create credentials:
   - **Gmail OAuth2** credential for the Gmail Trigger node (use the same Google OAuth client, or n8n's built-in Gmail credential flow).
2. Set environment variable for API key auth:
   - Docker: add `N8N_BLOCK_ENV_ACCESS_IN_NODE=false` is NOT needed; instead set the env var `INTERNAL_API_KEY` to match `.env`, referenced in workflows as `{{ $env.INTERNAL_API_KEY }}`.
   - For local n8n, set it in your shell before `npx n8n` or in n8n's environment config.

## Import workflows

Workflows → Import from File → import each JSON in `n8n/workflows/`:

| File | Purpose |
|---|---|
| `email_monitor.json` | Polls Gmail, calls `/api/emails/sync` |
| `classification.json` | Webhook → reclassify an email |
| `response_generation.json` | Webhook → generate/regenerate a draft |
| `approval.json` | Webhook → approve/reject a draft |
| `email_sending.json` | Webhook → send approved draft (single-use token) |
| `error_handling.json` | Error Trigger → logs failures to backend |
| `daily_summary.json` | Daily stats summary at 08:00 |

Activate **Email Monitor** and **Daily Summary**. The webhook workflows are called on demand (or can be triggered by the dashboard in future versions).

## Update webhook base URL

If n8n isn't at `http://localhost:5678`, update `WEBHOOK_URL` in `.env` and re-import or edit webhook nodes.

## Backend URL inside Docker

Workflows reference `http://backend:8000` (compose service name). For local dev against a local backend, replace with `http://localhost:8000`.
