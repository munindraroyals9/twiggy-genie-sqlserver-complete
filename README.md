# Twiggy Genie — SQL Server Edition

A full-stack competition implementation scaffold using FastAPI, Microsoft SQL Server, SQLAlchemy, a Streamable HTTP MCP server, a React/Vite frontend, and an evaluation harness.

## Included
- Original competition datasets in `data/` (120 restaurants, 3,000 dishes, 40 intents).
- SQL Server schema and idempotent JSON seeder; original IDs are preserved.
- Signup/login and required `POST /api/eval/token` contract.
- User-scoped restaurant/menu/cart/order APIs.
- Eight MCP tools: `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`, `track_order`, `cancel_order`.
- Short-lived, user-bound, cart-version-bound, single-use confirmation IDs.
- Diet/allergen checks in backend code; closed restaurant protection; ₹2,000 additional-confirmation enforcement.
- Order simulator endpoints and status history.
- React web UI and baseline evaluation runner.

## 1. Requirements
- Python 3.11–3.13 recommended.
- Microsoft SQL Server (Express or Developer) and SSMS.
- Microsoft ODBC Driver 18 for SQL Server.
- Node.js 18+ for frontend.
- VS Code.

## 2. Create database
In SSMS, connect to your SQL Server instance and run:

```sql
CREATE DATABASE python_connection;
GO
```

If you already have a database you want to use, update `DATABASE_URL` in `.env`.

## 3. Configure backend
Open the project root in VS Code. Do not create project files inside `.venv`.

PowerShell terminal:

```powershell
cd "E:\twiggy-genie"
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
Copy-Item .env.example .env
```

Edit `.env` and set `DATABASE_URL`. Examples:

Default instance:
```env
DATABASE_URL=mssql+pyodbc://@localhost/python_connection?driver=ODBC+Driver+18+for+SQL+Server&trusted_connection=yes&TrustServerCertificate=yes
```

Named SQLEXPRESS instance:
```env
DATABASE_URL=mssql+pyodbc://@localhost\SQLEXPRESS/python_connection?driver=ODBC+Driver+18+for+SQL+Server&trusted_connection=yes&TrustServerCertificate=yes
```

Install packages and seed:

```powershell
pip install -r backend\requirements.txt
cd backend
python seed_data.py
uvicorn app.main:app --reload
```

API docs: http://127.0.0.1:8000/docs

## 4. Start MCP server
Open a second terminal at the project root, activate `.venv`, then:

```powershell
cd mcp_server
python server.py
```

MCP Streamable HTTP endpoint: `http://127.0.0.1:8001/mcp` (default FastMCP mount path).
Pass `Authorization: Bearer <token>` on MCP requests.

## 5. Start frontend
Open another terminal:

```powershell
cd "E:\twiggy-genie\frontend"
npm install
npm run dev
```

Open http://localhost:5173

## 6. Required evaluator token
`POST http://127.0.0.1:8000/api/eval/token`

Example body:

```json
{
  "diet": "veg",
  "allergens": ["peanut"],
  "city": "Bengaluru",
  "budget": 500
}
```

Returns:

```json
{"token": "<JWT bearer token>"}
```

Every request creates a fresh isolated user.

## 7. API sequence
1. Create eval token or register/login.
2. Search restaurants.
3. Get menu (e.g. `R001`).
4. Add dish (e.g. `D0001`).
5. View cart.
6. Preview order; show preview to user.
7. Obtain explicit yes from user.
8. Place order with returned confirmation ID.
9. Track or cancel order.

The preview token is user-bound, expires, is single-use, and is invalidated by cart version changes. The backend also blocks totals above ₹2,000 pending an additional-confirmation mechanism; see the hardening note below.

## 8. Run tests/evaluation
From project root:

```powershell
pytest
```

Start the backend first, then:

```powershell
python evals\run_evals.py
```

The included baseline runner executes at least 25 sample intent profiles through the token and catalog APIs. It deliberately labels conversational success, tool-call counts and model cost as unmeasured until the LLM agent is connected.

## Important implementation notes / hardening before final submission
- The current frontend chat is a demo orchestration shell, not a completed LLM streaming agent. Connect the selected model and implement true multi-turn tool calling before claiming agent success.
- For orders over ₹2,000, `place_order` requires the separate `budget_confirmed=true` argument in addition to explicit user confirmation. The agent must only set it after receiving a second clear approval from the user.
- Delivery ETA currently uses restaurant coordinates only when a trusted user latitude/longitude is supplied; the current address-only profile uses a documented 20-minute fallback. Add geocoding or structured coordinates for exact travel-time scoring.
- MCP server uses the MCP SDK's FastMCP Context request headers; verify against the installed SDK version with an MCP Inspector/client.
- Add production rate limiting, email verification, refresh/revocation, CSRF strategy if cookie auth is used, secrets management, and deployment configuration before production.
