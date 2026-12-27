
import glob
import json
import time
from pathlib import Path

import requests

API_URL = "http://127.0.0.1:8000"
MCP_URL = "http://127.0.0.1:8001/mcp"
LIMIT = 40


def api_token(profile, budget):
    response = requests.post(
        f"{API_URL}/api/eval/token",
        json={
            "diet": profile.get("diet", "veg"),
            "allergens": profile.get("allergens", []),
            "city": profile.get("city", "Bengaluru"),
            "budget": budget,
        },
        timeout=15,
    )
    response.raise_for_status()
    return response.json()["token"]


def mcp_request(session_id, token, method, params, request_id):
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    }

    if session_id:
        headers["mcp-session-id"] = session_id

    response = requests.post(
        MCP_URL,
        headers=headers,
        json={
            "jsonrpc": "2.0",
            "id": request_id,
            "method": method,
            "params": params,
        },
        timeout=30,
        stream=True,
    )
    response.raise_for_status()

    session_id = response.headers.get("mcp-session-id") or session_id
    data_lines = []

    for line in response.iter_lines(decode_unicode=True):
        if line and line.startswith("data: "):
            data_lines.append(line[6:])

    if not data_lines:
        raise RuntimeError("MCP returned no JSON-RPC response")

    parsed = json.loads(data_lines[-1])

    if "error" in parsed:
        raise RuntimeError(str(parsed["error"]))

    return session_id, parsed.get("result")


def call_tool(session_id, token, name, arguments, request_id):
    session_id, result = mcp_request(
        session_id,
        token,
        "tools/call",
        {"name": name, "arguments": arguments},
        request_id,
    )

    if not isinstance(result, dict):
        raise RuntimeError(f"{name}: invalid MCP result")

    if result.get("isError"):
        raise RuntimeError(f"{name}: {result.get('content')}")

    content = result.get("content", [])
    if not content:
        return session_id, {}

    raw = content[0].get("text", "")

    try:
        return session_id, json.loads(raw)
    except (ValueError, TypeError):
        return session_id, {"text": raw}


def extract_list(data, key):
    if isinstance(data, list):
        return data

    if isinstance(data, dict):
        value = data.get(key, [])
        return value if isinstance(value, list) else []

    return []


def evaluate_intent(item, index):
    profile = item.get("profile", {})
    expected = item.get("expect", {})
    budget = expected.get("max_total") or profile.get("budget") or 500

    result = {
        "id": item.get("id", index),
        "status": "NOT_TESTABLE",
        "tool_calls": 0,
        "latency_ms": 0,
        "checks": [],
        "reason": "",
    }

    started = time.perf_counter()
    calls = 0

    try:
        token = api_token(profile, budget)

        session_id, _ = mcp_request(
            None,
            token,
            "initialize",
            {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {
                    "name": "twiggy-evaluator",
                    "version": "2.0",
                },
            },
            1,
        )

        session_id, tools = mcp_request(
            session_id,
            token,
            "tools/list",
            {},
            2,
        )

        if not isinstance(tools, dict):
            raise RuntimeError("Could not discover MCP tools")

        available = {
            tool.get("name")
            for tool in tools.get("tools", [])
        }

        required = {
            "search_restaurants",
            "get_menu",
            "add_to_cart",
            "view_cart",
            "preview_order",
            "place_order",
            "track_order",
            "cancel_order",
        }

        missing = required - available

        result["checks"].append({
            "check": "MCP tool discovery",
            "passed": not missing,
            "missing_tools": sorted(missing),
        })

        calls += 1

        if missing:
            raise RuntimeError(f"Missing MCP tools: {sorted(missing)}")

        city = profile.get("city", "Bengaluru")

        session_id, restaurants_data = call_tool(
            session_id,
            token,
            "search_restaurants",
            {"city": city},
            3,
        )
        calls += 1

        restaurants = extract_list(
            restaurants_data,
            "restaurants",
        )

        result["checks"].append({
            "check": "Restaurant search",
            "passed": len(restaurants) > 0,
            "restaurants_found": len(restaurants),
        })

        if not restaurants:
            raise RuntimeError("No restaurants returned")

        restaurant_id = restaurants[0].get("id")

        if not restaurant_id:
            raise RuntimeError("Restaurant ID missing")

        session_id, menu_data = call_tool(
            session_id,
            token,
            "get_menu",
            {"restaurant_id": restaurant_id},
            4,
        )
        calls += 1

        dishes = extract_list(menu_data, "dishes")

        if not dishes:
            dishes = extract_list(menu_data, "menu")

        result["checks"].append({
            "check": "Menu retrieval",
            "passed": len(dishes) > 0,
            "menu_items": len(dishes),
        })

        if not dishes:
            raise RuntimeError("Menu is empty or invalid")

        session_id, cart_data = call_tool(
            session_id,
            token,
            "view_cart",
            {},
            5,
        )
        calls += 1

        result["checks"].append({
            "check": "Cart retrieval",
            "passed": isinstance(cart_data, dict),
        })

        result["status"] = (
            "PASS"
            if all(check["passed"] for check in result["checks"])
            else "FAIL"
        )

        result["reason"] = (
            "MCP discovery, restaurant search, menu retrieval "
            "and cart retrieval completed."
        )

    except Exception as error:
        result["status"] = "FAIL"
        result["reason"] = str(error)

    finally:
        result["tool_calls"] = calls
        result["latency_ms"] = round(
            (time.perf_counter() - started) * 1000,
            1,
        )

    return result


def main():
    files = glob.glob(
        "dataset/**/intents.json",
        recursive=True,
    )

    if not files:
        raise FileNotFoundError("intents.json not found")

    intents = json.loads(
        Path(files[0]).read_text(encoding="utf-8")
    )[:LIMIT]

    results = []

    for index, item in enumerate(intents, start=1):
        result = evaluate_intent(item, index)
        results.append(result)

        print(
            f"[{index}/{len(intents)}] "
            f"Intent {result['id']}: {result['status']} "
            f"({result['latency_ms']} ms)"
        )

    passed = sum(r["status"] == "PASS" for r in results)
    failed = sum(r["status"] == "FAIL" for r in results)
    not_testable = sum(
        r["status"] == "NOT_TESTABLE" for r in results
    )

    total_calls = sum(r["tool_calls"] for r in results)
    total_latency = sum(r["latency_ms"] for r in results)
    count = len(results)

    summary = {
        "intents_evaluated": count,
        "passed": passed,
        "failed": failed,
        "not_testable": not_testable,
        "task_success_rate_percent": round(
            passed / count * 100, 1
        ) if count else 0,
        "average_tool_calls": round(
            total_calls / count, 2
        ) if count else 0,
        "average_latency_ms": round(
            total_latency / count, 1
        ) if count else 0,
        "evaluation_type": "Deterministic MCP integration smoke test",
        "estimated_llm_cost_usd": 0.0,
    }

    output = {
        "summary": summary,
        "results": results,
    }

    Path("evals").mkdir(exist_ok=True)

    Path("evals/results.json").write_text(
        json.dumps(output, indent=2),
        encoding="utf-8",
    )

    markdown = [
        "# Twiggy Genie Evaluation Results",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Intents Evaluated | {count} |",
        f"| Passed | {passed} |",
        f"| Failed | {failed} |",
        f"| Not Testable | {not_testable} |",
        f"| Smoke Test Success Rate | {summary['task_success_rate_percent']}% |",
        f"| Average Tool Calls | {summary['average_tool_calls']} |",
        f"| Average Latency | {summary['average_latency_ms']} ms |",
        "| Estimated LLM Cost | $0.0000 |",
        "",
        "Note: This is an MCP integration smoke test. "
        "It does not measure natural-language understanding, "
        "dietary correctness, allergen enforcement, or full order completion.",
    ]

    Path("evals/summary.md").write_text(
        "\n".join(markdown) + "\n",
        encoding="utf-8",
    )

    print("\n" + "\n".join(markdown))


if __name__ == "__main__":
    main()
