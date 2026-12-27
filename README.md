# Twiggy Genie

Order food from any AI assistant over MCP (Streamable HTTP), backed by a FastAPI commerce API, SQLite dataset (120 restaurants, 3,000 dishes across 6 Indian cities), and a React + Vite Genie web app.

## Quick Start (Local)

1. Backend (FastAPI on `http://127.0.0.1:8000`):
   uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
2. MCP Server (FastMCP Streamable HTTP on `http://127.0.0.1:8001/mcp`):
   python mcp_server/server.py
3. Frontend (React + Vite on `http://localhost:5173`):
   cd frontend && npm run dev

## Test Token & MCP Auth

curl.exe -s -X POST http://127.0.0.1:8000/api/eval/token `
  -H "Content-Type: application/json" `
  -d '{"diet":"veg","allergens":["peanuts"],"city":"Bengaluru","budget":500}'

Pass the returned `token` as `Authorization: Bearer <token>` on `/mcp`.

## Evaluation Results (40 Sample Intents)

The deterministic MCP integration smoke test was executed against all 40 dataset intent profiles.

| Metric | Result |
|---|---:|
| Intents Evaluated | 40 |
| Passed | 40 |
| Failed | 0 |
| Smoke Test Success Rate | 100.0% |
| Average MCP Tool Calls | 4.0 |
| Average Latency | 223.1 ms |
| Estimated LLM Cost | $0.0000 |

**Tested Operations:**
- MCP tool discovery
- Restaurant search
- Menu retrieval
- Cart retrieval

**Evaluation Scope:** This is an MCP integration smoke test. It verifies successful execution of the tested operations across 40 user profiles. It does not measure natural-language understanding, dietary or allergen enforcement, full order completion, or end-to-end agent accuracy.

Detailed results are available in `evals/results.json`, with the summary in `evals/summary.md`.

## Manual API Validation

The following API safeguards were manually tested:

1. Vegetarian users cannot add non-vegetarian dishes (HTTP 400).
2. Allergen matching handles singular/plural peanut names correctly (HTTP 400).
3. Orders above ₹2,000 require additional confirmation.
4. Orders can be placed using a valid confirmation ID.
5. Order tracking returns the correct order details.
6. Reusing a confirmation ID is rejected (HTTP 400).

These are manual API checks, separate from the 40-intent MCP integration smoke test.

