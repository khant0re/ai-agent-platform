# Atlas — AI Agent Platform

A business analytics workspace that connects a web assistant to five read-only analytical tools over the **Model Context Protocol (MCP)**. Explore synthetic e-commerce revenue, order volume, product rankings and regional sales in Kazakhstan.

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi&logoColor=white)
![MCP](https://img.shields.io/badge/MCP-stdio-6651C7)
![SQLite](https://img.shields.io/badge/SQLite-read--only-003B57?logo=sqlite)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)

## Highlights

- Browser-based analytics workspace with KPI cards, monthly revenue chart, product ranking and evidence panels.
- A FastAPI backend and a separate MCP stdio server implemented with the official Python MCP SDK.
- Five typed analytical tools backed by deterministic in-memory SQLite queries.
- Two modes: an offline deterministic demo agent and an optional LLM-powered tool-calling agent.
- Explicit tool allowlist, parameter validation, bounded LLM iterations, local-only default binding.
- Synthetic, reproducible dataset for January–June 2026. Currency: KZT. Revenue only includes completed orders.
- Automated integration tests and GitHub Actions CI.

## Quick start (macOS / Linux)

Requires Python 3.12+ and internet access for dependency installation.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open **http://127.0.0.1:8000**. The default mode does not use an API key or external model.

Or use the startup script:

```bash
sh start.sh
```

### Docker

```bash
docker compose up --build
```

Docker publishes port 8000 on loopback only. Stop with `docker compose down`.

## Optional LLM mode

The demo mode is rule-based, **not an LLM**. To enable real model tool calling, copy `.env.example` to `.env` and configure a trusted OpenAI-compatible Chat Completions endpoint and model that supports function calls:

```dotenv
LLM_BASE_URL=https://your-provider.example/v1
LLM_MODEL=your-tool-capable-model
LLM_API_KEY=your-api-key
```

Run `sh start.sh` or start Uvicorn with `--env-file .env`. Then choose **LLM agent** in the UI. The backend discovers MCP tool schemas, passes them to the model, executes approved calls through MCP, and sends results back for synthesis. Questions and returned synthetic analytics may be transmitted to the configured endpoint. Provider charges may apply. Never commit a real `.env` file.

The LLM loop is exercised against a mock HTTP provider in tests; compatibility with a particular real provider must be verified using your credentials.

## Example questions

- Summarize total sales revenue.
- Show monthly sales growth.
- Which products lead by revenue?
- Compare sales across regions.
- How much revenue was generated in June?
- What are the top product categories?
- Покажи выручку за июнь.

In demo mode questions are independent and matched to supported English/Russian keywords. Arbitrary natural-language queries, live data and write operations are not supported.

## Architecture

```mermaid
flowchart LR
  UI[Browser workspace] -->|HTTP JSON| API[FastAPI]
  API --> Router[Agent orchestrator]
  Router <-->|Optional tool calling| LLM[Configured LLM]
  Router <-->|MCP stdio| MCP[Analytics MCP server]
  MCP --> DB[(Synthetic SQLite data)]
```

| Tool | Purpose |
| --- | --- |
| `sales_summary` | Completed revenue, orders, units, average order value |
| `monthly_sales` | Revenue and order counts by month |
| `top_products` | Product ranking by completed revenue |
| `regional_sales` | Comparison of city-level sales |
| `category_sales` | Product category comparison |

The MCP server can also run independently over stdio:

```bash
python -m app.mcp_server
```

## API

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/health` | API status and LLM configuration flag |
| GET | `/api/overview` | Dashboard metrics and breakdowns |
| POST | `/api/ask` | Run an independent analysis question |
| GET | `/docs` | Interactive OpenAPI reference |

```bash
curl -X POST http://127.0.0.1:8000/api/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"Show monthly sales growth","mode":"demo"}'
```

The response contains `answer`, `mode` and `trace`: tool names, arguments and actual structured results.

## Project structure

```
app/
  data.py          deterministic read-only data access
  mcp_server.py    typed analytics tool server
  agent.py         MCP client, routing and optional LLM loop
  main.py          FastAPI routes
static/            responsive browser UI
tests/             data / API / MCP integration tests
.github/workflows/ CI
```

## Tests

```bash
python -m unittest discover -s tests -v
```

Coverage includes data reconciliation, invalid input, actual MCP subprocess discovery and calls, API endpoint behavior, unknown or destructive requests, and a mocked LLM tool-call round trip. No API key is needed. GitHub Actions executes the same suite after pushing the repository.

## Scope and limitations

Local portfolio demonstration only. The synthetic dataset regenerates deterministically; it is not connected to any enterprise or production systems. No authentication, multi-tenancy, persistent conversation history, rate limiting or deployment hardening is provided. Do not expose the application publicly with an LLM API key. Dashboard values are gross completed-order revenue, not profit, financial reporting or forecasts.

Dependencies and the MCP protocol implementation are documented at:
- [Model Context Protocol Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [FastAPI](https://fastapi.tiangolo.com/)
