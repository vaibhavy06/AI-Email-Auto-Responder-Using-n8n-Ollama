#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/.."

[ -f .env ] || cp .env.example .env

echo "== LAER setup =="
if curl -sf http://localhost:11434/api/tags >/dev/null; then
  echo "Ollama: running"
else
  echo "Ollama not reachable — install from https://ollama.com, then: ollama pull llama3.1:8b"
fi

if command -v docker >/dev/null; then
  docker compose up -d --build
  echo "Frontend: http://localhost:5173  n8n: http://localhost:5678  API: http://localhost:8000/docs"
else
  echo "Docker not found — see docs/setup.md"
fi
