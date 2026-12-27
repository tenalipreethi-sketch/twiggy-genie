# Twiggy Genie

**Order food from any AI assistant over MCP (Streamable HTTP).**

Twiggy Genie is an MCP-powered food ordering platform backed by a FastAPI commerce API, SQLite database, and React + Vite web application.

The project includes 120 restaurants and 3,000 dishes across six Indian cities.

## 1. Technology Stack

- Backend: Python, FastAPI, SQLAlchemy
- Database: SQLite
- MCP: FastMCP, Streamable HTTP
- Frontend: React, Vite
- Evaluation: Python integration smoke tests

## 2. Project Structure

```text
Twiggy-Genie/
├── backend/
├── mcp_server/
├── frontend/
├── dataset/
├── evals/
├── .env.example
├── README.md
└── ARCHITECTURE.md
```

## 3. Quick Start (Local Setup)

### Prerequisites

- Python 3.13+
- Node.js and npm
- Git

### Backend

From the project root:

```powershell
pip install -r backend/requirements.txt
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

Backend API: `http://127.0.0.1:8000`

API documentation: `http://127.0.0.1:8000/docs`

### MCP Server

Open another terminal from the project root:

```powershell
python mcp_server/server.py
```

MCP endpoint: `http://127.0.0.1:8001/mcp`

### Frontend

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Frontend: `http://localhost:5173`

## 4. Environment Configuration

See `.env.example` for the frontend API configuration.

```env
VITE_API_URL=http://127.0.0.1:8000
```

For local development, the frontend uses the local backend URL by default.

For deployment, configure `VITE_API_URL` to point to the deployed backend.

No real credentials or secret values are included in `.env.example`.

## 5. Test Login and Authentication

Twiggy Genie uses dynamically generated Bearer tokens instead of fixed username/password credentials.

Create a test profile using:

```powershell
curl.exe -X POST http://127.0.0.1:8000/api/eval/token `
  -H "Content-Type: application/json" `
  -d '{"diet":"veg","allergens":["peanuts"],"city":"Bengaluru","budget":500}'
```

Supported profile fields:

- `diet`: veg, jain, eggetarian, nonveg
- `allergens`: list of restricted allergens
- `city`: city name
- `budget`: positive numeric budget

The API returns a generated token.

Pass it to authenticated requests using:

```text
Authorization: Bearer <token>
```

Use the same token when accessing authenticated MCP tools.

No fixed test credentials are required.

## 6. Features and Status

| Feature | Status |
|---|---|
| Restaurant discovery | Implemented |
| Menu retrieval | Implemented |
| User profile and token generation | Implemented |
| Bearer authentication | Implemented |
| Cart management | Implemented |
| Order preview | Implemented |
| Order placement | Implemented |
| Dietary restriction checks | Implemented |
| Allergen validation | Implemented |
| High-value order confirmation | Implemented |
| Order tracking | Implemented |
| Order lifecycle simulation | Implemented |
| MCP tool integration | Implemented |
| Real payment processing | Not implemented |
| Real restaurant dispatch | Not implemented |

## 7. MCP Tools

The MCP server exposes eight tools through Streamable HTTP:

1. `search_restaurants`
2. `get_menu`
3. `add_to_cart`
4. `view_cart`
5. `preview_order`
6. `place_order`
7. `track_order`
8. `cancel_order`

## 8. Evaluation Results (40 Sample Intents)

A deterministic MCP integration smoke test was executed against 40 dataset intent profiles.

| Metric | Result |
|---|---:|
| Intents Evaluated | 40 |
| Passed | 40 |
| Failed | 0 |
| Smoke Test Success Rate | 100.0% |
| Average MCP Tool Calls | 4.0 |
| Average Latency | 223.1 ms |
| Estimated LLM Cost | $0.0000 |

### Tested Operations

- MCP tool discovery
- Restaurant search
- Menu retrieval
- Cart retrieval

**Evaluation scope:** These results represent the tested MCP integration operations. They do not measure natural-language understanding, dietary or allergen enforcement, full order completion, or end-to-end agent accuracy.

Detailed results:

- `evals/results.json`
- `evals/summary.md`

## 9. Manual API Validation

The following safeguards were manually tested:

1. Vegetarian users cannot add non-vegetarian dishes (HTTP 400).
2. Peanut allergen matching handles singular/plural names (HTTP 400).
3. Orders above ₹2,000 require additional confirmation.
4. Orders can be placed using a valid confirmation ID.
5. Order tracking returns correct order details.
6. Reusing a confirmation ID is rejected (HTTP 400).

These checks are separate from the 40-intent integration smoke test.

## 10. AI Usage Log

AI assistance was used during development for:

- Brainstorming project architecture and implementation approaches.
- Debugging Python, FastAPI, MCP, and React integration issues.
- Improving frontend layout and usability.
- Preparing documentation and evaluation summaries.
- Reviewing errors and troubleshooting deployment configuration.

The project code, implementation decisions, testing, and final integration were reviewed and validated by the developer.

## 11. Architecture

See [ARCHITECTURE.md](ARCHITECTURE.md) for:

- System architecture diagram
- Main components
- Data model and relationships
- Order lifecycle
- Security and validation
- Design trade-offs
- Limitations

## 12. Deployment

- Frontend: Vercel
- Backend: Render
- Repository: GitHub

The free hosting configuration may experience cold starts after periods of inactivity.

## 13. Limitations

- Ordering is a demonstration workflow.
- Payments and delivery are simulated.
- No real restaurant dispatch is performed.
- SQLite is intended for MVP-scale usage.
- Natural-language agent accuracy has not been independently benchmarked.