"""Runs at least 25 supplied intents through the API's token and catalog/cart surfaces.
Full conversational end-to-end scoring requires an LLM/MCP client; this harness records
a deterministic baseline and reports unsupported conversational cases transparently.
"""
import json, time, statistics
from pathlib import Path
import httpx

ROOT = Path(__file__).resolve().parents[1]
INTENTS = json.loads((ROOT / "data" / "intents.json").read_text(encoding="utf-8"))
BASE = "http://127.0.0.1:8000"

def run():
    rows, latencies = [], []
    with httpx.Client(base_url=BASE, timeout=30) as client:
        for item in INTENTS[:25]:
            started = time.perf_counter()
            p = item.get("profile", {})
            response = client.post("/api/eval/token", json={
                "diet": p.get("diet", "nonveg"),
                "allergens": p.get("allergens", []),
                "city": p.get("city", "Bengaluru"),
                "budget": p.get("budget", 500),
                "delivery_address": p.get("delivery_address", "")
            })
            ok = response.status_code == 200
            if ok:
                token = response.json()["token"]
                headers = {"Authorization": f"Bearer {token}"}
                catalog = client.get("/api/restaurants", headers=headers)
                ok = catalog.status_code == 200
            elapsed = (time.perf_counter() - started) * 1000
            latencies.append(elapsed)
            rows.append({"intent": item.get("id", len(rows)+1), "baseline_api_ok": ok,
                         "latency_ms": round(elapsed, 2),
                         "note": "Token and restaurant API smoke test; conversational expectation not scored."})
    successes = sum(x["baseline_api_ok"] for x in rows)
    report = {
        "intents_run": len(rows),
        "baseline_api_success_rate": successes / len(rows) if rows else 0,
        "constraint_violations_observed": "Not scored by baseline harness",
        "average_tool_calls": "Not measured by baseline harness",
        "average_latency_ms": round(statistics.mean(latencies), 2) if latencies else 0,
        "estimated_cost": "Not measured; depends on configured model/provider",
        "results": rows
    }
    out = ROOT / "evals" / "baseline_report.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    run()
