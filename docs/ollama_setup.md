# Ollama Setup

All AI inference runs locally through Ollama. There is no cloud fallback.

## Install

- Windows: https://ollama.com/download/windows
- Or Docker: the compose file includes an `ollama` service.

## Pull models

```powershell
ollama pull llama3.1:8b        # primary classifier/generator (recommended)
# lighter alternative on weak hardware:
ollama pull llama3.2:3b
# optional semantic memory:
ollama pull nomic-embed-text
```

## Configure

```env
OLLAMA_BASE_URL=http://localhost:11434   # host mode
# or http://host.docker.internal:11434   # backend in Docker, Ollama on host
# or http://ollama:11434                  # Ollama as compose service
OLLAMA_MODEL=llama3.1:8b
OLLAMA_EMBEDDING_MODEL=nomic-embed-text
```

## Model selection guide

| Hardware | Recommended model |
|---|---|
| 8+ GB VRAM / 16+ GB RAM | `llama3.1:8b` |
| 4–8 GB RAM | `llama3.2:3b` or `qwen2.5:3b` |
| CPU only, low RAM | `llama3.2:1b` (quality reduced) |

## Verify

```powershell
curl http://localhost:11434/api/tags
```

The dashboard's **System Health** page shows Ollama status and installed models. If Ollama is down, classification/drafting pause gracefully — ingestion and the UI keep working.
