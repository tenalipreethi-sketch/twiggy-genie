# Architecture

- **Commerce API (`backend/`)**: FastAPI + SQLAlchemy + SQLite (`POST /api/eval/token`, search/ETA filters, menus, carts, orders, lifecycle simulator).
- **MCP Server (`mcp_server/server.py`)**: FastMCP over Streamable HTTP at `/mcp` with per-user Bearer auth and 8 tools.
- **Genie Web App (`frontend/`)**: React + Vite UI for profile, search, cart, and order tracking.
- **Evals (`evals/run_evals.py`)**: Runs 30 intents from `dataset/` and writes `evals/results.json` and `evals/summary.md`.
