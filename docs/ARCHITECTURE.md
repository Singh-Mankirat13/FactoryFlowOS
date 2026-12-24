# FactoryFlow OS — System Architecture

> **Tagline:** *Managing Every Part of Your Factory. One Intelligent OS.*

## 1. Architectural Overview

FactoryFlow OS is a unified single-page business operating platform for automobile manufacturing workshops. All operational departments — Dashboard, Inventory, Suppliers, Orders & Material Consumption, AI Knowledge Centre (RAG), Employees, and Business Analytics — run over a single cohesive backend API and PostgreSQL database.

```mermaid
flowchart LR
    UI["React + Vite Industrial HUD\n(Tailwind, Framer Motion, Recharts)"] -->|HTTPS / REST JSON + JWT| API["FastAPI Backend (/api/v1)"]
    API --> AUTH["RBAC & JWT Auth\n(Argon2/bcrypt)"]
    API --> BIZ["Service Layer\n(Transactions, Stock Rules, Ledger)"]
    BIZ --> REPO["Repository Layer\n(SQLAlchemy ORM)"]
    REPO --> PG[("PostgreSQL 17 + pgvector")]
    API --> RAG["Python RAG Pipeline\n(Extraction, Chunking, Embeddings)"]
    RAG --> PG
    RAG -->|Configurable HTTPS| LLM["LLM / Embedding Provider\n(OpenAI / Gemini / Ollama)"]
```

---

## 2. Repository Layout

```text
FactoryFlowOS/
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── assets/          # Workshop visual assets & industrial icons
│   │   ├── components/      # Shared HUD panels, tables, modals, badges, navbar
│   │   ├── hooks/           # Scroll spy, auth state, API data hooks
│   │   ├── layouts/         # Single-page continuous control-room shell
│   │   ├── sections/        # 7 department views (Dashboard..Analytics)
│   │   ├── services/        # Typed API client & auth interceptor
│   │   ├── styles/          # Industrial HUD CSS tokens & Tailwind base
│   │   └── App.jsx
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── backend/
│   ├── alembic/             # Database schema migrations
│   ├── app/
│   │   ├── api/             # FastAPI versioned routers (/api/v1)
│   │   ├── core/            # Config, security (JWT/Argon2), permissions, logging
│   │   ├── db/              # Engine, session management, base metadata
│   │   ├── models/          # SQLAlchemy ORM models (16 relational + vector tables)
│   │   ├── repositories/    # Data-access queries & locking helpers
│   │   ├── schemas/         # Pydantic v2 request/response schemas
│   │   ├── services/        # Transactional business logic & RAG orchestration
│   │   └── main.py          # Application factory & health endpoint
│   ├── tests/               # Pytest integration & unit suite
│   ├── alembic.ini
│   └── requirements.txt
├── docs/
│   ├── ARCHITECTURE.md
│   └── ROADMAP.md
├── scripts/                 # Local setup & PostgreSQL/pgvector bootstrap helpers
├── docker-compose.yml
├── DEVELOPMENT_PROGRESS.md
└── README.md
```

---

## 3. Core Technical Decisions (Why, How, Alternatives & Trade-offs)

### 3.1 Continuous Single-Page Department Architecture (No Multi-Page Router Bloat)
- **Why:** Workshop supervisors and managers switch rapidly between stock alerts, active production orders, supplier pricing, and floor attendance. Reloading separate pages breaks situational awareness.
- **How:** All 7 departments live on one scrollable industrial HUD page linked by a sticky translucent top command bar (`IntersectionObserver` scroll-spy + smooth scrolling) with lazy/stateful sub-panels (modals/drawers for editing & creation).
- **Trade-off:** Initial bundle must stay lean and each department section must be cleanly isolated in `src/sections/` so state updates in Inventory do not re-render Analytics charts unnecessarily.

### 3.2 Layered FastAPI Backend (`api` -> `services` -> `repositories` -> `models`)
- **Why:** Keeping SQL queries and multi-table transactions inside route handlers creates untestable monoliths and race conditions (e.g., two orders consuming the same brake rotors simultaneously).
- **How:** Route handlers validate input with Pydantic and enforce RBAC dependencies; Services orchestrate atomic `Session` transactions (e.g., row-level `SELECT ... FOR UPDATE` when deducting inventory); Repositories encapsulate SQLAlchemy queries.
- **Alternative:** Active Record / Fat routers (faster for tiny CRUD demos, fragile for inventory & financial ledger integrity).

### 3.3 PostgreSQL 17 + `pgvector` Single Database Store
- **Why:** Financial correctness, foreign-key integrity, and semantic vector retrieval live side-by-side without syncing two separate databases (e.g., Postgres + Pinecone/Chroma).
- **How:** Transactional tables use `NUMERIC(14, 2)` for currency and `NUMERIC(12, 3)` / `INTEGER` for quantities; `document_chunks` stores `VECTOR(dim)` columns alongside document ownership/role metadata so access control filters happen inside the same SQL query as cosine similarity search.
- **Trade-off:** Coupling vector search with PostgreSQL requires installing the `pgvector` extension alongside PostgreSQL, which is handled cleanly via Docker (`pgvector/pgvector:pg17`) and local Windows binaries.

### 3.4 Password Hashing & JWT RBAC (`Owner`, `Administrator`, `Manager`, `Employee`)
- **Why:** Frontend hiding does not protect payroll, financial ledgers, or confidential engineering SOPs.
- **How:** Passwords are hashed using Argon2id (`argon2-cffi` / `pwdlib`, falling back only where configured; primary Argon2id). Stateless JWT access tokens carry `sub` (user ID) and `role` claims, validated on every protected FastAPI route via `Depends(require_roles(...))`.
- **RBAC Matrix (Summary):**
  - `Owner`: Full control across financials, payroll/performance, user roles, suppliers, inventory, orders, and restricted RAG documents.
  - `Administrator`: System & user management, full operational CRUD, RAG library management, analytics.
  - `Manager`: Inventory adjustments, supplier management, order creation/fulfillment, floor attendance/performance, departmental RAG docs.
  - `Employee`: Read operational inventory/orders, log own attendance/tasks, query public/departmental RAG docs.

### 3.5 Transparent, Inspectable Python RAG Pipeline
- **Why:** Hiding chunking, embedding, and prompt assembly inside heavy black-box frameworks makes debugging citations and access leaks difficult.
- **How:** Explicit Python stages:
  1. **Validation & Extraction:** File type/size checks (`PDF`, `DOCX`, `TXT`), pure-Python extractors (`pypdf`, `python-docx`).
  2. **Chunking:** Sliding-window sentence/paragraph-aware splitter with page/section metadata.
  3. **Embedding & Storage:** Configurable provider (`openai`, `gemini`, `ollama`, or deterministic local fallback when unconfigured for offline testing) writing vectors to `document_chunks`.
  4. **Access-Filtered Retrieval & Grounded Answer:** Pre-filter chunks by user's `role` and `department_id` before vector distance ranking; return exact source citations; refuse to hallucinate when context is empty or LLM credentials are absent.

### 3.6 Phase 12 Future AI Automation Readiness (Deferred Scope)
- **Why:** Future autonomous monitoring, procurement, order scheduling, financial anomaly detection, and bonus recommendation agents must never bypass accounting rules or move money silently.
- **How:** Data models maintain immutable `stock_movements`, `financial_transactions`, timestamps, and clear service boundaries so future LangGraph tool-calling agents invoke audited service methods behind explicit human-approval states (`pending_approval` -> `approved` -> `executed`), with zero automatic payment transfers.

---

## 4. Strict Industrial HUD Design System

- **Aesthetic:** Futuristic industrial control room / manufacturing operations HUD. Sharp metallic edges (`2px`–`6px` radius), subtle 1px hairline grids, crisp telemetry typography, subtle translucent glass layers without neon blur bloat.
- **Palette:**
  - Main background: `#0F1115`
  - Primary surface: `#15181A`
  - Secondary surface: `#1D2126`
  - Component / control surface: `#2C3239`
  - Primary border: `#3A434D` | Secondary border: `#4F5964`
  - Primary highlight: `#627383` | Secondary highlight: `#8C939C`
  - Primary text: `#E8F0F5` | Ice-blue highlight: `#BFD5E8`
  - Chart semantic palette: Steel Blue (`#5B84B1`), Pale Ice Blue (`#BFD5E8`), Muted Gold (`#C69C53`), Industrial Green (`#4F9A76`), Muted Red (`#B85C5C`).
