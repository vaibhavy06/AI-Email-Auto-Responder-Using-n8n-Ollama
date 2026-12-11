"""Health check: backend, database, Ollama. Exit 0 if all reachable."""
import json
import sys
import urllib.request

BASE = "http://localhost:8000"
OLLAMA = "http://localhost:11434"


def get(url):
    with urllib.request.urlopen(url, timeout=5) as r:
        return json.loads(r.read())


def main() -> int:
    ok = True
    try:
        h = get(f"{BASE}/api/health")
        print(f"backend: OK ({h.get('app')})")
    except Exception as e:
        print(f"backend: FAIL {e}")
        ok = False
    try:
        s = get(f"{BASE}/api/system/status")
        o = s.get("ollama", {})
        print(f"ollama: {'OK' if o.get('available') else 'UNAVAILABLE'} "
              f"model={o.get('model')} error={o.get('error')}")
        ok = ok and o.get("available", False)
    except Exception as e:
        print(f"system status: FAIL {e}")
        ok = False
    try:
        tags = get(f"{OLLAMA}/api/tags")
        print(f"ollama tags: {len(tags.get('models', []))} model(s) installed")
    except Exception as e:
        print(f"ollama direct: FAIL {e}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
