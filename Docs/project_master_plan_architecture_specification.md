# Project Master Plan: Nexus Catalog Platform

**Architecture Specification & Engineering Reference**  
**Stack:** React (Vite) + FastAPI + PostgreSQL (`pgvector`) + LangGraph + Model Context Protocol (MCP)

---

## 1. Domain Rationale: Why Products & Inventory?

Retaining the **Products / Catalog / Inventory** domain provides the ideal foundation for both standard transactional web mechanics and downstream autonomous AI workflows:

- **Clean Role & Permission Boundaries:** Guests can freely browse and search catalog entries, while administrative write operations (Create, Update, Delete) require valid authentication.
- **Progressive Auth Strategy:** Begins with standard email/password and JWT access tokens, smoothly expanding into Google OAuth 2.0 and automated refresh token rotation.
- **Natural AI Agent Tooling:** An autonomous agent (via LangGraph) can query live stock, check prices, search specifications, and execute inventory adjustments.
- **Seamless RAG Grounding:** Product descriptions, specs, and user reviews can be embedded directly into PostgreSQL using `pgvector` for natural language semantic search (e.g., *"quiet keyboard for night typing"*).
- **Extensibility via MCP:** Exposing product inspection and stock update tools through the Model Context Protocol allows hosts like Claude Desktop or Cursor to interface directly with your catalog.

---

## 2. System Topography & Component Flow

```
[ Public Guests ] ----> ( Read-Only Access ) -----\
                                                    +--> [ React Frontend ]
[ Authenticated ] ----> ( JWT Access / Refresh ) -/       |  - AuthContext (<AuthProvider>)
[ Google OAuth2 ] ----> ( Google ID Token ) ------/       |  - Protected Route Guards (Route Security)
                                                          |  - Controlled Forms & Catalog Views
                                                          v
                                                  [ FastAPI Gateway ]
                                                     - CORS Middleware & Strict URL Whitelists
                                                     - Auth: /signup, /login, /refresh, /google
                                                     - Products: CRUD Endpoints
                                                     - Depends(get_db, get_current_user)
                                                          |
                       +----------------------------------+----------------------------------+
                       |                                                                     |
                       v                                                                     v
          [ PostgreSQL Persistence ]                                            [ LangGraph Agent Loop ]
             - users table (passlib/bcrypt + oauth_sub)                            - Stateful ReAct Agent
             - refresh_tokens table (rotation & revocation)                        - Tool Calling & State Graphs
             - products table (relational CRUD)                                    - RAG Semantic Retrieval
             - pgvector extension (embeddings)                                               |
                                                                                             v
                                                                                   [ MCP Server Interface ]
                                                                                      - Exposes Tools & Resources
                                                                                      - Claude / Cursor Interop
```

---

## 3. Project Directory Hierarchy

```text
nexus-catalog/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── auth.py          # /signup, /login, /refresh, /oauth/google
│   │   │   └── products.py      # Product CRUD (Protected C/U/D, Public Read)
│   │   ├── core/
│   │   │   ├── config.py        # Environment settings (DB URL, JWT Secret, Google Client ID)
│   │   │   └── security.py      # Password hashing, Access & Refresh token management
│   │   ├── db/
│   │   │   ├── session.py       # SQLAlchemy engine & get_db generator
│   │   │   └── base.py          # Declarative Base registry
│   │   ├── models/
│   │   │   ├── user.py          # SQLAlchemy User entity (id, email, hashed_password, auth_provider)
│   │   │   ├── token.py         # SQLAlchemy RefreshToken entity (token, user_id, expires_at)
│   │   │   └── product.py       # SQLAlchemy Product entity (id, title, price, stock)
│   │   ├── schemas/
│   │   │   ├── user.py          # Pydantic models (UserCreate, UserResponse, TokenResponse)
│   │   │   └── product.py       # Pydantic models (ProductCreate, ProductResponse)
│   │   └── main.py              # FastAPI instance, CORS, router mounting
│   ├── requirements.txt         # fastapi, uvicorn, sqlalchemy, psycopg2-binary, passlib, python-jose, google-auth
│   └── .env                     # Local credentials, Google OAuth keys & DB parameters
│
└── frontend/
    ├── src/
    │   ├── api/
    │   │   ├── client.js        # Auth calls: apiLogin, apiSignup, apiRefresh, apiGoogleAuth
    │   │   └── products.js      # Product CRUD network calls (attaches Bearer Token automatically)
    │   ├── context/
    │   │   └── AuthContext.jsx  # Global auth pipeline: accessToken, refresh lifecycle, login, logout
    │   ├── components/
    │   │   ├── Navbar.jsx       # Header with dynamic login/logout & Google auth triggers
    │   │   ├── ProtectedRoute.jsx # Route guard redirecting unauthenticated URL traffic
    │   │   ├── Form.jsx         # Controlled auth form with dynamic Sign In / Sign Up toggle
    │   │   └── ProductModal.jsx # Create/Edit item modal dialog
    │   ├── pages/
    │   │   ├── CatalogPage.jsx  # Public viewing gallery
    │   │   ├── ManagePage.jsx   # Admin management table (Protected CRUD actions)
    │   │   └── AuthPage.jsx     # Login / Signup landing view
    │   ├── App.jsx              # BrowserRouter & <AuthProvider> wrapper
    │   └── main.jsx
    ├── package.json
    └── vite.config.js
```

---

## 4. API Endpoint & Security Matrix

| Endpoint | HTTP Method | Access Level | Description & Security Payload |
|---|---|---|---|
| `/auth/signup` | POST | **Public** | Accepts `{ email, password }`; hashes password and creates record in PostgreSQL. |
| `/auth/login` | POST | **Public** | Validates credentials; returns `{ access_token, refresh_token, token_type: "bearer" }`. |
| `/auth/refresh` | POST | **Public (Token Guarded)** | Exchanges a valid refresh token for a brand-new access token (token rotation). |
| `/auth/google` | POST | **Public** | Accepts Google OAuth 2.0 credential token; verifies with Google API, returns app tokens. |
| `/products/` | GET | **Public** | Returns all active products for the storefront/catalog view. |
| `/products/{id}` | GET | **Public** | Returns single product details by primary key ID. |
| `/products/` | POST | **Protected** | Creates new product record. Requires valid `Authorization: Bearer <access_token>`. |
| `/products/{id}` | PUT | **Protected** | Updates existing product. Validates bearer token via `Depends(get_current_user)`. |
| `/products/{id}` | DELETE | **Protected** | Deletes product record from database. Rejects unauthenticated requests. |

---

## 5. URL & Route Security Protocol

### Frontend Routing Security (React Router)
- **Unauthorized Redirection:** The `<ProtectedRoute>` component intercepts direct URL manipulation (e.g., manually entering `/manage` in the browser bar). If `isAuthenticated` is `false`, it replaces the navigation stack and directs the user to `/login`.
- **Silent Refresh Interceptor:** The API client intercepts HTTP `401 Unauthorized` responses, attempts a refresh call via `/auth/refresh`, updates the `accessToken` in memory, and replays the original request before failing.

### Backend URL & Gateway Security (FastAPI)
- **Strict CORS Origin Whitelisting:** Prevents cross-origin requests from untrusted domains. Restricts accepted browser traffic strictly to the configured React Vite dev/prod URLs.
- **Dependency Guard (`get_current_user`):** Protected routes never rely on client state; every request validates the `Authorization: Bearer <access_token>` signature and expiration before hitting business logic.

---

## 6. React Frontend State Architecture (`AuthContext`)

Authentication state is decoupled from individual page views by wrapping all routes in a global `AuthProvider`:

```jsx
// src/context/AuthContext.jsx
import { createContext, useContext, useState } from 'react';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(localStorage.getItem('token') || null);
  const [email, setEmail] = useState(localStorage.getItem('email') || null);

  const login = (newToken, userEmail, refreshToken = null) => {
    localStorage.setItem('token', newToken);
    localStorage.setItem('email', userEmail);
    if (refreshToken) {
      localStorage.setItem('refreshToken', refreshToken);
    }
    setToken(newToken);
    setEmail(userEmail);
  };

  const logout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('email');
    localStorage.removeItem('refreshToken');
    setToken(null);
    setEmail(null);
  };

  return (
    <AuthContext.Provider
      value={{
        token,
        email,
        login,
        logout,
        isAuthenticated: !!token,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
```

---

## 7. Sequential Implementation Roadmap

### Milestone 1: Baseline FastAPI Authentication & Model Setup (Current Step)
- Define SQLAlchemy `User` model (`id`, `email`, `hashed_password`).
- Implement password hashing with `passlib` (bcrypt) and JWT generation with `python-jose`.
- Build `/auth/signup` and `/auth/login` returning the primary access token.
- Wire React `Form.jsx` and `AuthContext.jsx` to store the access token and redirect to `/catalog` or `/manage`.

### Milestone 2: Product CRUD Protection, Route Guards & Google OAuth 2.0
- Integrate existing product CRUD routes into the unified FastAPI backend.
- Apply `Depends(get_current_user)` to create, update, and delete endpoints.
- Add `<ProtectedRoute>` guards to secure frontend admin URLs.
- Integrate **Google OAuth 2.0**:
  - Add Google Sign-In button on the frontend.
  - Implement `/auth/google` on FastAPI to verify Google ID tokens and issue application access tokens.

### Milestone 3: Refresh Token Lifecycle & Route Security Hardening
- Implement dual-token architecture:
  - Short-lived Access Token (15 minutes).
  - Long-lived Refresh Token (7 days) stored in database with rotation/revocation support.
- Implement automated Axios/Fetch response interceptor in React to silently refresh tokens on `401` errors.
- Lock down CORS parameters and backend path permissions.

### Milestone 4: LangGraph Agent & Vector RAG Integration
- Initialize the `pgvector` extension in the PostgreSQL instance.
- Create vector embedding tables for product specs, catalogs, and documentation.
- Construct a LangGraph cyclic state machine equipped with:
  - Inventory inspection tools (checking stock, price, category).
  - RAG vector search tools (semantic retrieval on customer requests).

### Milestone 5: Model Context Protocol (MCP) Server
- Expose catalog lookup, semantic search, and stock update tools via a standalone Python MCP server.
- Connect LangGraph agent to consume tools dynamically through MCP.
- Enable zero-code host integration with Claude Desktop, Cursor, or local LLMs (via Ollama).

---

## 8. Production Readiness & Security Protocols

- **Credential Isolation:** Database connection strings, JWT secret keys, Google Client IDs, and LLM keys are stored strictly in `.env` files and validated via Pydantic Settings (`BaseSettings`).
- **Deterministic Database Sessions:** All SQLAlchemy sessions execute through FastAPI's generator dependency (`Depends(get_db)`), ensuring connections close predictably after each request.
- **Short-Lived Access Tokens & Rotation:** Access tokens remain strictly ephemeral (15–30 minutes). Refresh tokens are rotated upon use to eliminate replay attacks.
- **Safe Agent Guardrails:** Write operations triggered by the agent (e.g., deleting items or zeroing stock) require human confirmation nodes before execution.