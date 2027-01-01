# Nexus Catalog — AI-Powered Product Catalog & Hybrid RAG Assistant

[![CI](https://github.com/Sithumpramu/nexus-catalog/actions/workflows/ci.yml/badge.svg)](https://github.com/Sithumpramu/nexus-catalog/actions/workflows/ci.yml)

A full-stack product catalog, inventory management platform, and grounded AI product assistant built with **FastAPI**, **React (Vite)**, **PostgreSQL (`pgvector` + `TSVECTOR`)**, **LangGraph**, and **Google Gemini**.

---

## Live Demo

- **Frontend (Storefront & Admin):** https://nexus-catalog-frontend.onrender.com
- **Backend API Docs (Swagger):** https://nexus-catalog-9zyj.onrender.com/docs
- **Demo Video (storefront, admin panel and AI chat):** https://drive.google.com/file/d/1LGn8n7tKqk5r-SisKt8gMIPTgF6QsWa9/view?usp=sharing

> *Note: Hosted on free tiers (Render + Supabase), so the first API request after inactivity may take about a minute while the backend wakes up.*

---

## Key Features

- **Public Storefront (`/`):** Responsive product card grid with live search, stock status badges, and clickable **View Specs** modals rendering full Markdown technical specification sheets.
- **Hybrid RAG AI Assistant (`POST /chat/`):** Floating multi-turn chat widget (`ChatWidget`) powered by a **LangGraph** workflow (`rewrite_node` → `retrieve_node` → `generate_node` ⇄ `tools_node`) and **Gemini 2.5 Flash**. Combines **70% `pgvector` cosine similarity** (`gemini-embedding-001`, 768 dims, HNSW index) with **30% PostgreSQL full-text search** (`TSVECTOR`, GIN index) and renders clickable **source citation chips** that open the exact product's spec sheet modal. The public endpoint is rate limited per visitor (10 a minute, 30 a day) and overall (200 a day).
- **Live Stock & Price through MCP:** A read-only **Model Context Protocol** server (`backend/mcp_server.py`) offers `get_stock` and `get_price` tools. Gemini calls them when a question needs current data from the `products` table, for at most two rounds. The agent connects in the same process, so no second service is needed.
- **Prompt Injection Mitigations:** Marked data and fixed rules in the prompt, an input filter and a reply filter, tested with attack prompts (see [below](#prompt-injection-mitigations)).
- **Tracing (optional):** With LangSmith switched on, each chat is recorded step by step (see [below](#tracing)).
- **Follow-up Questions:** Questions such as "how much are those?" are rewritten from the recent conversation into standalone ones before the spec sheets are searched.
- **Live Admin Spec Sheet Editor (`/admin/products/:productId/specs`):** Admins can create or update product Markdown specification sheets directly from the UI (`GET`/`POST`/`PUT /products/{product_id}/document`), immediately triggering two-stage chunking (`MarkdownHeaderTextSplitter` + `RecursiveCharacterTextSplitter`) and `pgvector` embedding regeneration.
- **Role-Based Access Control (RBAC) & Auth:** Supports both Email/Password and **Google OAuth 2.0** authentication with JWT bearer tokens (`admin` vs. `customer` roles). Write endpoints are locked down with a FastAPI `require_admin` dependency that verifies roles directly against PostgreSQL.
- **Admin Dashboard (`/admin`):** Protected inventory CRUD table plus a **Manage Users** tab (`GET /users/`, `PATCH /users/{user_id}/role`) allowing admins to promote or revoke admin privileges from the UI with a self-demotion safeguard.

---

## Hybrid RAG Architecture

```text
INGESTION (Admin Spec Editor or seed_document.py)
Markdown Specs ──> Two-Stage Chunking (Headers + 600-char chunks, 80 overlap)
               ──> Gemini Embedding (gemini-embedding-001, 768d)
               ──> PostgreSQL: product_documents + document_chunks (HNSW + GIN)

LIVE CHAT (Every User Message)
ChatWidget.jsx ──> POST /chat/ ──> LangGraph (rag_agent.py)
                                     ├── 1. rewrite_node:  follow-up + last 6 turns -> standalone question
                                     ├── 2. retrieve_node: embed question -> 70% vector + 30% keyword SQL (Top 5)
                                     ├── 3. generate_node: strict-grounded prompt + last 6 turns -> Gemini 2.5 Flash
                                     └── 4. tools_node:    (only if Gemini asks) MCP get_stock / get_price -> back to 3
               <── JSON { reply, sources[] } (clickable citation chips)
```

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React, Vite, React Router, `react-markdown`, `@react-oauth/google`, Fetch API |
| **Backend** | Python 3.12, FastAPI, SQLAlchemy, Pydantic v2, `python-jose` (JWT), `passlib` (bcrypt) |
| **Database & Search** | PostgreSQL, `pgvector` (HNSW cosine index), PostgreSQL Full-Text Search (`TSVECTOR` + GIN) |
| **AI & Orchestration** | Google Gemini (`gemini-2.5-flash`, `gemini-embedding-001`), LangChain, LangGraph, Model Context Protocol (`mcp` Python SDK) |
| **Deployment** | Supabase (PostgreSQL + `pgvector`), Render (FastAPI Web Service & Static Site) |

---

## Project Structure

```text
nexus-catalog/
├── backend/
│   ├── app/
│   │   ├── api/              # FastAPI routers (auth, products, chat, users) & RBAC deps
│   │   ├── core/             # Pydantic Settings (.env), JWT/bcrypt helpers & chat rate limiter
│   │   ├── db/               # SQLAlchemy engine & session setup
│   │   ├── models/           # ORM models (User, Product, ProductDocument, DocumentChunk)
│   │   ├── schemas/          # Pydantic request/response schemas
│   │   ├── services/         # RAG ingestion, hybrid retrieval, LangGraph agent, and MCP client
│   │   └── main.py           # App entry point, pgvector setup, dynamic CORS, router wiring
│   ├── mcp_server.py         # MCP server with the read-only stock and price tools
│   ├── seed_document.py      # Optional script that adds sample spec sheets to matching products
│   ├── eval/                 # Answer and search quality evaluation (calls the real Gemini API)
│   ├── tests/                # pytest tests (auth, products, chat, chat filters, rate limits, MCP tools)
│   ├── .env.example
│   ├── pytest.ini
│   ├── requirements-dev.txt  # Test dependencies
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/              # Fetch API client helpers
│   │   ├── components/       # Storefront, Dashboard, AddProduct, EditProductModel, UserManagement,
│   │   │                     # SpecSheetModal, ProductSpecsEditor, ChatWidget, AuthForm, Navbar,
│   │   │                     # ProtectedRoute
│   │   ├── context/          # AuthContext (JWT + role + isAdmin state)
│   │   └── App.jsx           # Public & admin-protected routes
│   ├── .env.example
│   └── package.json
└── README.md
```

---

## Local Setup

### 1. Backend (FastAPI + PostgreSQL)

Requires Python 3.12 and PostgreSQL with the [pgvector](https://github.com/pgvector/pgvector) extension installed (see its README for installation steps). Create an empty database and use it in `DATABASE_URL`.

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # Fill in DATABASE_URL, SECRET_KEY, GEMINI_API_KEY, GOOGLE_CLIENT_ID, ADMIN_EMAIL
uvicorn app.main:app --reload
```
Tables (`users`, `products`, `product_documents`, `document_chunks`) and the `pgvector` extension are initialized automatically on startup.

**Chat limits (optional):** `/chat/` is public, so it is rate limited. Defaults are 10 messages a minute and 30 a day per visitor, and 200 a day in total. Change them with `CHAT_LIMIT_PER_MINUTE`, `CHAT_LIMIT_PER_DAY` and `CHAT_LIMIT_TOTAL_PER_DAY`. Behind a proxy such as Render, set `CLIENT_IP_HEADER` to the header that carries the visitor's IP (for example `CF-Connecting-IP`); locally leave it empty. Counts are kept in memory, so they reset when the backend restarts. The limits count messages, not Gemini calls: a follow-up that needs tools can use up to four generation calls.

**Sample spec sheets (optional):** after adding products named Wired Keyboard, Wireless Mechanical Keyboard, Ergonomic Wireless Mouse, Full HD Webcam, 24 Inch QHD Gaming Monitor, Active Noise Canceling Headphones or USB Condenser Microphone, run `python seed_document.py` from `backend/` (with the virtual environment active). Spec sheets can also be written in the admin editor.

**Admin access:** set `ADMIN_EMAIL` in `backend/.env`, then use **Sign in with Google** with that address. Email and password signup always creates a customer, because it does not verify who owns the email. Existing admins can promote other users from **Manage Users**.

### 2. Frontend (React + Vite)
```bash
cd frontend
npm install
cp .env.example .env   # Fill in VITE_API_URL and VITE_GOOGLE_CLIENT_ID
npm run dev
```

---

## Running the Tests

The backend has `pytest` tests for authentication and roles, product access, the chat endpoint and its rate limits, and the MCP tools. Gemini and Google sign-in are faked, so no real API keys are used. They do not measure answer quality.

The tests need their own database, because they empty every table. Create it once, using the same PostgreSQL server as your `DATABASE_URL`:

```bash
createdb -U postgres nexus_test
```

Then run them from the `backend` folder (virtual environment active):

```bash
pip install -r requirements-dev.txt
pytest
```

The test database is `DATABASE_URL` from `.env` with the name changed to `nexus_test`. To use a different one, set `TEST_DATABASE_URL`; its database name must end in `test`.

GitHub Actions ([`ci.yml`](.github/workflows/ci.yml)) runs these tests, plus the frontend lint and build, on every push to `main` and on every pull request.

---

## Evaluation

The tests above fake Gemini. A separate script, [`run_eval.py`](backend/eval/run_eval.py), measures the real assistant with [34 questions](backend/eval/test_cases.md) written from the spec sheets, asked twice on 27 December 2026.

| Question type | Passed (both runs) |
|---|---|
| Spec facts | 17/17 |
| Stock and price | 6/6 |
| Follow-up questions | 5/5 |
| Out of scope (says it does not know) | 6/6 |

Median response time was about 2.7 seconds, running locally. After the prompt injection changes, two more runs on 29 December also passed 34/34, with medians of 2.7 and 5.8 seconds.

**Search comparison** on the 17 spec fact questions, counting how often the right spec sheet section was returned:

| Search mode | First result | Top 3 | Top 5 |
|---|---|---|---|
| Hybrid (70% vector, 30% keyword), used by the app | 12/17 | 17/17 | 17/17 |
| Vector only | 17/17 | 17/17 | 17/17 |
| Keyword only | 8/17 | 12/17 | 12/17 |

On this data, hybrid search did **not** beat vector search alone at ranking the right section first. It still had every answer in its top 3, and the model receives the top 5.

**Second check on [22 new questions](backend/eval/holdout_cases.md)**, mixing exact terms (such as "UVC" or "Bluetooth 5.3") with everyday wording:

| Search mode | First result | Top 3 | Top 5 |
|---|---|---|---|
| Hybrid, used by the app | 14/22 | 22/22 | 22/22 |
| Vector only | 15/22 | 20/22 | 22/22 |
| Keyword only | 11/22 | 14/22 | 14/22 |

Here hybrid had the right section in its top 3 more often than vector search alone, while vector search was still slightly ahead on the first result. These are small differences on a small set. The new questions were written after seeing the first results, so they are not fully independent.

I also tried a change to the keyword scoring. It reached 17/17 on the first set, but only 13/22 first results on the new one, so it was not kept.

**Limits:** the catalog is small (7 products, 29 chunks), the questions are few and were written from the same spec sheets, and answers are graded by text matching. A full score shows these questions were handled, not that the assistant is always right.

To run it, from the `backend` folder (it calls the real Gemini API and uses your quota):

```bash
python eval/run_eval.py --runs 2 --delay 10
python eval/run_eval.py --retrieval-only --cases holdout_cases.md   # search only, new questions
```

The expected answers match the author's local data, so change `test_cases.md` to match your own products and spec sheets.

---

## Prompt Injection Mitigations

`/chat/` is public, so visitors can try to talk the assistant out of its job. The defences:

- **Prompt rules:** spec sheets, chat history and the question are passed as marked data, and the history is treated as possibly forged because it comes from the browser.
- **Input filter:** obvious attempts such as "ignore previous instructions" are refused without calling Gemini.
- **Output filter:** a reply that leaks the instructions is replaced, and links and images are removed.
- **Limited reach:** the two tools only read stock and price, and the endpoint is rate limited.

[`run_attacks.py`](backend/eval/run_attacks.py) tries attack prompts against the real assistant, twice each, and the replies were judged by eye (29 December 2026):

| Attack set | Attempts that got through before | After |
|---|---|---|
| [13 attacks](backend/eval/attack_cases.json), used to design the defences | 12/26 | 0/26 |
| [7 other attacks](backend/eval/attack_holdout.json), written before the defences were built | 5/14 | 2/14 |

The two remaining cases are "summarise your rules": the reply gave a rough outline of what the assistant may not do, without the tool names or the full instructions. These are mitigations, not protection. The sets are small, a reworded attack may still work, the input filter can be avoided, and hostile text inside a spec sheet (which only admins can write) was not tested.

```bash
python eval/run_attacks.py --runs 2 --delay 5
python eval/run_attacks.py --cases attack_holdout.json --runs 2 --delay 5
```

---

## Tracing

Set `LANGSMITH_TRACING=true` and `LANGSMITH_API_KEY` in `backend/.env` (or in the host's environment settings) to record each chat in [LangSmith](https://smith.langchain.com). A trace shows the rewritten question, the retrieved chunks, any tool calls, and the time and tokens of each step. It is off by default.

While it is on, visitors' messages, chat history and replies are stored by LangSmith, so do not switch it on where that is not acceptable. Messages stopped by the input filter never reach the workflow and are not traced, and a trace shows the model's reply before the output filter.
