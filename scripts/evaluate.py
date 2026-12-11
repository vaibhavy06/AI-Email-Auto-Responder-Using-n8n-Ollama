"""Evaluate classifier accuracy against tests/dataset/sample_emails.json.

Requires a running Ollama with the configured model. Run from backend/:
    python scripts/evaluate.py
"""
import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.prompts import load_prompt, render  # noqa: E402
from app.services.ollama_service import OllamaService  # noqa: E402

DATASET = Path(__file__).resolve().parent.parent / "tests" / "dataset" / "sample_emails.json"

FIELDS = ["category", "intent", "priority", "requires_reply"]


async def main() -> None:
    emails = json.loads(DATASET.read_text())
    ollama = OllamaService()
    h = await ollama.health()
    if not h["available"]:
        print("Ollama unavailable:", h.get("error"))
        sys.exit(1)

    template = load_prompt("classifier.txt")
    results = []
    latencies = []

    for em in emails:
        prompt = render(
            template,
            sender=em["from"], sender_name=em["from"],
            subject=em["subject"], received_at="2026-01-01T00:00:00+00:00",
            body=em["body"],
        )
        try:
            data, ms = await ollama.classify_email({"id": em["id"]}, prompt)
            latencies.append(ms)
        except Exception as e:
            print(f"[{em['id']:2}] {em['name']}: ERROR {e}")
            results.append({"id": em["id"], "name": em["name"], "ok": False})
            continue

        exp = em["expected"]
        misses = []
        for f in FIELDS:
            if f in exp and str(data.get(f, "")).lower() != str(exp[f]).lower():
                misses.append(f"{f}: got '{data.get(f)}' want '{exp[f]}'")
        ok = not misses
        results.append({"id": em["id"], "name": em["name"], "ok": ok, "misses": misses,
                        "pred": {f: data.get(f) for f in FIELDS}})
        print(f"[{'PASS' if ok else 'FAIL'}] {em['id']:2} {em['name']}")
        for m in misses:
            print(f"        {m}")

    passed = sum(1 for r in results if r["ok"])
    print(f"\nAccuracy: {passed}/{len(results)} ({100*passed/len(results):.0f}%)")
    if latencies:
        print(f"Avg classification latency: {sum(latencies)/len(latencies):.0f} ms "
              f"(model={ollama.model})")

    out = Path(__file__).resolve().parent / "eval_results.json"
    out.write_text(json.dumps({"accuracy": passed / len(results), "results": results}, indent=2))
    print(f"Results written to {out}")


if __name__ == "__main__":
    asyncio.run(main())
