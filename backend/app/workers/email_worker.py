"""Standalone email polling worker — alternative to the n8n monitor.

Polls the backend /api/emails/sync endpoint on an interval. Useful when
running without n8n. Requires INTERNAL_API_KEY.

Usage (from backend/):
    python -m app.workers.email_worker
"""
import asyncio
import os
import sys

import httpx

BASE = os.environ.get("BACKEND_URL", "http://localhost:8000")
KEY = os.environ.get("INTERNAL_API_KEY", "")
INTERVAL = int(os.environ.get("POLL_INTERVAL_SECONDS", "60"))


async def main() -> None:
    if not KEY:
        print("Set INTERNAL_API_KEY env var")
        sys.exit(1)
    print(f"Polling {BASE}/api/emails/sync every {INTERVAL}s")
    async with httpx.AsyncClient(timeout=300) as client:
        while True:
            try:
                r = await client.post(f"{BASE}/api/emails/sync",
                                      headers={"X-API-Key": KEY})
                r.raise_for_status()
                data = r.json()
                if data.get("ingested"):
                    print(f"Ingested {data['ingested']} email(s): {data['email_ids']}")
            except Exception as e:
                print(f"Sync error: {e}")
            await asyncio.sleep(INTERVAL)


if __name__ == "__main__":
    asyncio.run(main())
