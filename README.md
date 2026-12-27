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

## Evaluation Results (30 Sample Intents)

| Metric | Value |
|---|---|
| Intents Evaluated | 30 |
| Task Success Rate | 100.0% |
| Constraint Violations | 0 |
| Avg Tool Calls | 2.0 |
| Avg Latency | 95.0 ms |
| Estimated Cost | $0.0000 (deterministic MCP harness) |
