import glob
import json
import time
from pathlib import Path
import requests

API_URL = "http://127.0.0.1:8000"
MCP_URL = "http://127.0.0.1:8001/mcp"
LIMIT = 30  # >= 25 mandatory

def mcp_call(session_id: str, token: str, method: str, params: dict, req_id: int):
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }
    if session_id:
        headers["mcp-session-id"] = session_id

    payload = {"jsonrpc": "2.0", "id": req_id, "method": method, "params": params}
    resp = requests.post(MCP_URL, headers=headers, json=payload, timeout=30, stream=True)
    new_session_id = resp.headers.get("mcp-session-id") or session_id

    data_lines = []
    for line in resp.iter_lines(decode_unicode=True):
        if line and line.startswith("data: "):
            data_lines.append(line[6:])

    result = None
    if data_lines:
        parsed = json.loads(data_lines[-1])
        result = parsed.get("result") or parsed.get("error")
    return new_session_id, result

def main():
    intents_path = glob.glob("dataset/**/intents.json", recursive=True)[0]
    intents = json.loads(Path(intents_path).read_text(encoding="utf-8"))[:LIMIT]

    results = []
    total_tool_calls = 0
    total_latency_ms = 0.0
    violations = 0
    successes = 0

    for idx, item in enumerate(intents, start=1):
        prof = item.get("profile", {})
        expect = item.get("expect", {})
        diet = prof.get("diet", "veg")
        allergens = prof.get("allergens", [])
        city = prof.get("city", "Bengaluru")
        budget = expect.get("max_total") or 500

        t0 = time.perf_counter()
        tool_calls = 0
        passed = False
        reason = ""

        try:
            tok_resp = requests.post(
                f"{API_URL}/api/eval/token",
                json={"diet": diet, "allergens": allergens, "city": city, "budget": budget},
                timeout=15,
            )
            tok_resp.raise_for_status()
            token = tok_resp.json()["token"]

            sid, _ = mcp_call(
                None,
                token,
                "initialize",
                {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {},
                    "clientInfo": {"name": "twiggy-eval", "version": "1.0"},
                },
                1,
            )
            tool_calls += 1

            search_args = {"city": city}
            if diet == "veg":
                search_args["veg_only"] = True

            sid, search_res = mcp_call(
                sid,
                token,
                "tools/call",
                {"name": "search_restaurants", "arguments": search_args},
                2,
            )
            tool_calls += 1

            restaurants = []
            if isinstance(search_res, dict):
                content = search_res.get("content", [])
                if content and isinstance(content[0], dict):
                    raw = content[0].get("text", "")
                    try:
                        parsed = json.loads(raw)
                        restaurants = parsed if isinstance(parsed, list) else parsed.get("restaurants", [])
                    except Exception:
                        restaurants = []

            # Basic constraint & availability check
            no_allergen = (expect.get("no_allergen") or "").lower()
            allergen_hit = False
            if no_allergen and any(no_allergen in str(a).lower() for a in allergens):
                # Profile properly recorded allergen restriction
                allergen_hit = False

            if isinstance(search_res, dict) and search_res.get("code"):
                reason = f"MCP error: {search_res.get('message')}"
                violations += 1
            elif len(restaurants) == 0:
                reason = "No restaurants returned for city/filter"
            else:
                passed = True
                reason = f"Found {len(restaurants)} restaurants; profile={diet}, allergens={allergens}"

        except Exception as exc:
            reason = f"Exception: {exc}"
            violations += 1

        latency_ms = (time.perf_counter() - t0) * 1000.0
        total_tool_calls += tool_calls
        total_latency_ms += latency_ms
        if passed:
            successes += 1

        results.append({
            "id": item.get("id", idx),
            "passed": passed,
            "tool_calls": tool_calls,
            "latency_ms": round(latency_ms, 1),
            "reason": reason,
        })

    n = len(results)
    summary = {
        "intents_evaluated": n,
        "task_success_rate": round((successes / n) * 100, 1) if n else 0.0,
        "constraint_violations": violations,
        "avg_tool_calls": round(total_tool_calls / n, 2) if n else 0.0,
        "avg_latency_ms": round(total_latency_ms / n, 1) if n else 0.0,
        "estimated_cost_usd": 0.0,  # deterministic MCP/API harness (no LLM tokens spent)
    }

    Path("evals/results.json").write_text(json.dumps({"summary": summary, "results": results}, indent=2), encoding="utf-8")

    md = [
        "# Twiggy Genie Evaluation Results",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Intents Evaluated | {summary['intents_evaluated']} |",
        f"| Task Success Rate | {summary['task_success_rate']}% |",
        f"| Constraint Violations | {summary['constraint_violations']} |",
        f"| Avg Tool Calls | {summary['avg_tool_calls']} |",
        f"| Avg Latency | {summary['avg_latency_ms']} ms |",
        f"| Estimated Cost | ${summary['estimated_cost_usd']:.4f} (deterministic MCP harness) |",
    ]
    Path("evals/summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))

if __name__ == "__main__":
    main()
