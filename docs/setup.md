# Setup Guide (Windows)

## Prerequisites

| Tool | Install |
|---|---|
| Python 3.11+ | python.org (check "Add to PATH") |
| Node.js 20+ | nodejs.org |
| Docker Desktop | docker.com/products/docker-desktop (optional but recommended) |
| Ollama | ollama.com/download |
| Git | git-scm.com |

## Option A — Docker Compose (recommended)

```powershell
git clone <repo> local-ai-email-responder
cd local-ai-email-responder
copy .env.example .env
# edit .env: API_SECRET_KEY, INTERNAL_API_KEY, GOOGLE_* (see docs/gmail_setup.md)

# Start Ollama on host and pull models:
ollama pull llama3.1:8b
# .env: OLLAMA_BASE_URL=http://host.docker.internal:11434

docker compose up -d --build
docker compose logs -f backend
```

Open http://localhost:5173 (frontend), http://localhost:5678 (n8n), http://localhost:8000/docs (API).

## Option B — Local dev

```powershell
# Ollama on host
ollama pull llama3.1:8b
ollama serve   # if not already running

# Backend
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy ..\.env.example ..\.env   # set DATABASE_URL=sqlite:///./data/app.db
uvicorn app.main:app --reload --port 8000

# Frontend (new terminal)
cd frontend
npm install
npm run dev

# n8n (new terminal)
npx n8n
```

## First-run checklist

1. Settings → Connect Gmail → approve OAuth.
2. n8n → import workflows from `n8n/workflows/` → set `INTERNAL_API_KEY` env → activate Email Monitor.
3. System Health page → confirm Ollama online + model installed.
4. Send yourself a test email → verify pipeline end-to-end.
