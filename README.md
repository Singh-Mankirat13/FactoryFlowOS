# FactoryFlow OS

**An AI-Powered Operating System for Automobile Manufacturing Workshops**
*Managing Every Part of Your Factory. One Intelligent OS.*

FactoryFlow OS is a full-stack, PostgreSQL-backed single-page business management platform connecting seven core workshop departments:

1. **Factory Dashboard** — Real-time inventory, low-stock alerts, active suppliers, monthly orders, expenditure, and capital telemetry.
2. **Inventory** — Searchable, sortable stock control with critical/low/healthy thresholds and immutable stock movement history.
3. **Suppliers** — Directory, contacts, supplied parts, historical pricing, delivery SLAs, and multi-supplier comparison.
4. **Orders & Material Consumption** — Production orders backed by atomic stock validation, deduction, consumption logging, and financial ledger entries.
5. **AI Knowledge Centre (RAG)** — Role-scoped workshop SOP/manual ingestion (`PDF`, `DOCX`, `TXT`), `pgvector` semantic search, and source-cited answers.
6. **Employees** — Departmental allocation, attendance, working hours, task completion, and balanced performance telemetry.
7. **Business Analytics** — Historical revenue, expenses, profit & loss, consumption, supplier spending, and performance charts.

## Tech Stack

- **Frontend:** React, Vite, JavaScript, Tailwind CSS, Framer Motion, Recharts
- **Backend:** Python, FastAPI, Pydantic, SQLAlchemy, Alembic
- **Database:** PostgreSQL 17 + `pgvector`
- **AI / RAG:** Custom Python extraction, chunking, embedding, and retrieval pipeline with configurable LLM providers (`OpenAI`, `Gemini`, `Ollama`)
- **Infrastructure:** Docker, Docker Compose, environment configuration

## Quickstart

### Option A: Docker Compose

```bash
cp .env.example .env
docker compose up --build
```

- Frontend: `http://localhost:5173`
- Backend API / Docs: `http://localhost:8000/api/v1/docs`
- Health Check: `http://localhost:8000/api/v1/health`

### Option B: Local Windows Development (Without Docker)

1. Copy `.env.example` to `.env` and configure `SECRET_KEY`, `DATABASE_URL`, and optional LLM/embedding keys (`OPENAI_API_KEY`, `GEMINI_API_KEY`, or `OLLAMA_BASE_URL`).
2. Bootstrap local user-space PostgreSQL 17 + `pgvector`:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\scripts\setup_local_postgres.ps1
   powershell -ExecutionPolicy Bypass -File .\scripts\start_local_postgres.ps1
   ```
3. Run migrations, optional development seed, and start FastAPI:
   ```powershell
   cd backend
   .\.venv\Scripts\python.exe -m alembic upgrade head
   .\.venv\Scripts\python.exe -m app.db.seed
   .\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
   ```
4. Start the frontend:
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

### Seeded Development Accounts (`app.db.seed`)

| Role | Email | Password |
|---|---|---|
| `Owner` | `owner@factoryflow.io` | `FactoryOwner2026!` |
| `Administrator` | `admin@factoryflow.io` | `FactoryAdmin2026!` |
| `Manager` | `manager@factoryflow.io` | `FactoryMgr2026!` |
| `Employee` | `operator@factoryflow.io` | `FactoryEmp2026!` |

### Automated Verification

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

## Documentation

- [System Architecture](docs/ARCHITECTURE.md)
- [Engineering Roadmap](docs/ROADMAP.md)
- [Deferred Automation Readiness (Phase 12)](docs/AUTOMATION_READINESS.md)
- [Development Progress Log](DEVELOPMENT_PROGRESS.md)
