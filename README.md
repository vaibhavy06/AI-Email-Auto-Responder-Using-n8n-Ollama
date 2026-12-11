# Local AI Email Responder

**Your Inbox, Intelligently Managed. Powered Locally. Controlled by You.**

A privacy-first AI email assistant: Gmail emails are classified, prioritized, and answered by a **locally hosted Ollama LLM** — orchestrated by **n8n**, served by **FastAPI**, reviewed in a **React dashboard**, with mandatory human-in-the-loop approval before anything is sent.

No email content ever leaves your machine for AI inference.

## Architecture

```
Gmail → n8n monitor → FastAPI → Ollama (local) → draft → approval queue → React UI → approve → Gmail send
```

See [docs/architecture.md](docs/architecture.md) for the full diagram and design decisions.

## Quick start (Docker)

```powershell
# 1. Install Docker Desktop, then:
cd local-ai-email-responder
copy .env.example .env          # then edit .env
docker compose up -d --build
```

Services: backend `:8000`, frontend `:5173` (via nginx `:5173`→80? see compose), n8n `:5678`, Ollama `:11434`.

> Note: in compose, frontend maps host 5173 → container 80. Backend API is at `http://localhost:8000`.

## Quick start (local dev, no Docker)

```powershell
# Prereqs: Python 3.11+, Node 20+, Ollama installed (ollama.com)
ollama pull llama3.1:8b
ollama pull nomic-embed-text   # optional, for semantic memory

# Backend
cd backend
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy ..\.env.example ..\.env   # edit values
uvicorn app.main:app --reload --port 8000

# Frontend (new terminal)
cd frontend
npm install
npm run dev                     # http://localhost:5173

# n8n (new terminal, or use Docker: docker run -p 5678:5678 docker.n8n.io/n8nio/n8n)
npx n8n                         # http://localhost:5678
```

Then import the workflows from `n8n/workflows/` into n8n and activate **LAER - Email Monitor**.

## Gmail setup

See [docs/gmail_setup.md](docs/gmail_setup.md) — create a Google Cloud project, enable the Gmail API, configure OAuth consent screen, create credentials, set `GOOGLE_CLIENT_ID`/`GOOGLE_CLIENT_SECRET`/`GOOGLE_REDIRECT_URI` in `.env`, then click **Connect Gmail** in Settings.

## n8n setup

See [docs/n8n_setup.md](docs/n8n_setup.md). Set the `INTERNAL_API_KEY` environment variable in n8n to match `.env`.

## Testing

```powershell
cd backend
pytest
```

23 tests covering Gmail parsing, schema validation, idempotent ingestion, approval state machine, single-use send tokens, and prompt-injection guardrails.

## Safety model

- **Approval required** is the default mode. Nothing is sent without explicit approval.
- Send tokens are single-use; duplicate sends are impossible by design.
- Auto-send (controlled mode) requires allowlists + confidence ≥ 0.85 + daily limits + kill switch.
- Legal/financial/job-decision/complaint/suspicious mail is **never** auto-sent.
- Email content is fenced as untrusted data in every LLM prompt.

## Known limitations

- Single-user local app; no multi-user auth yet.
- Semantic memory (ChromaDB) is optional and disabled by default.
- Ollama must be running for AI features; the app degrades gracefully without it.
- n8n workflows are importable JSON — credentials must be configured in the n8n UI.
# AI-Email-Auto-Responder-Using-n8n-Ollama
