# Testing

## Backend unit/integration tests

```powershell
cd backend
pip install -r requirements.txt
pytest -q
```

Coverage:

- `test_gmail_parsing.py` — MIME parsing, multipart, attachments, threading headers
- `test_schemas.py` — JSON extraction, Pydantic validation
- `test_ingestion.py` — idempotent ingest, thread grouping
- `test_approval.py` — approve/reject state machine, single-use send tokens, double-approve safety
- `test_security.py` — prompt-injection guardrails in prompts, suspicious-phrase detection, validation failure modes

## Manual end-to-end test

1. `ollama pull llama3.1:8b` (or smaller model) and start Ollama.
2. Start backend (`uvicorn app.main:app --reload`) and frontend (`npm run dev`).
3. Connect Gmail in Settings.
4. Import + activate `n8n/workflows/email_monitor.json` in n8n.
5. Send a test email to yourself → watch it appear in Inbox → draft appears in Approval Queue → approve → verify send.

## Evaluation dataset

`backend/tests/dataset/` (or `docs/`) contains 20+ synthetic emails with expected classifications — use with the eval script to measure classification accuracy on your hardware.

## What is NOT yet covered

- Live Gmail API integration tests (require real OAuth — manual).
- Load/performance benchmarks — run `scripts/evaluate.py` against real Ollama.
- Frontend component tests — manual verification + `npm run build` typecheck.
