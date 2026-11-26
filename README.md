# Nexus Catalog: AI Powered Inventory and Product Assistant

A full stack inventory management and product catalog web application built with **FastAPI**, **React (Vite)**, and **PostgreSQL (`pgvector`)**. The platform pairs a public product catalog and authenticated inventory management with an AI assistant powered by **Google Gemini**, **LangChain**, and **LangGraph**.

---

## Key Features

* **Public Catalog and Inventory Management:** Browse available products on the public dashboard (`/`), view detailed product specification sheets, and manage inventory items when authenticated.
* **JWT Authentication:** Secures protected inventory routes using JWT bearer tokens issued by FastAPI and persisted in browser `localStorage`.
* **Multi Turn AI Chat Assistant:** Floating interactive chat widget (`ChatWidget`) connected to a FastAPI conversational endpoint (`POST /chat/`).
* **Hybrid RAG Pipeline (In Progress):** Stores product specification sheets in PostgreSQL (`product_documents`), slices content via LangChain text splitters, generates 768 dimension embeddings with Gemini (`gemini-embedding-001`), and indexes vectors with `pgvector` alongside PostgreSQL full text search (`tsvector`).
* **Agentic Tool Integration (Planned):** Upcoming Model Context Protocol (MCP) tools orchestrated by LangGraph for live stock and pricing queries.

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | React, Vite, JavaScript, CSS, Fetch API |
| **Backend** | Python, FastAPI, SQLAlchemy, Pydantic |
| **Database** | PostgreSQL, `pgvector`, PostgreSQL Full Text Search (`tsvector`) |
| **AI and Orchestration** | Google GenAI SDK (`gemini-2.5-flash`), LangChain, LangGraph, `gemini-embedding-001` |
| **Authentication** | JWT Bearer Tokens (`localStorage`) |

---

## Project Structure

```text
nexus-catalog/
├── backend/                  # FastAPI application, SQLAlchemy models, AI & RAG services
│   ├── app/
│   │   ├── api/              # Route handlers (auth, products, chat)
│   │   ├── core/             # Configuration and security utilities
│   │   ├── db/               # Database session and base setup
│   │   ├── models/           # SQLAlchemy ORM models (products, documents, chunks)
│   │   ├── schemas/          # Pydantic request and response schemas
│   │   └── services/         # AI chat and LangChain RAG ingestion services
│   └── requirements.txt
├── frontend/                 # React + Vite single page application
│   ├── src/
│   │   ├── api/              # Fetch API request helpers and auth headers
│   │   ├── components/       # UI views & widgets (Dashboard, AuthForm, ChatWidget, Product modals)
│   │   ├── context/          # Authentication state context
│   │   └── App.jsx           # Application routing
│   └── package.json
└── README.md
```
