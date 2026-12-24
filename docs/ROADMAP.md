# FactoryFlow OS — Engineering Roadmap

All phases are executed strictly in order. Every major phase requires verification, automated/manual testing, updating `DEVELOPMENT_PROGRESS.md`, committing, and pushing to `origin` (`main`) before advancing.

| Phase | Scope | Exit / Verification Gate |
|---|---|---|
| **0. Inspection & Planning** | Inspect workspace, Git repo, runtimes & missing prerequisites; author Architecture & Roadmap | Docs committed & pushed to `main` |
| **1. Foundation** | React+Vite+Tailwind+Framer Motion+Recharts scaffold; FastAPI+SQLAlchemy+Alembic scaffold; Docker Compose; local PostgreSQL 17 + pgvector runtime; `/api/v1/health` | Frontend loads, Backend starts, PostgreSQL + pgvector connects, health check passes |
| **2. Frontend Design** | Complete single-page Industrial HUD across all 7 departments (Dashboard, Inventory, Suppliers, Orders, AI Knowledge, Employees, Analytics) with clearly labelled development data | Sticky scroll-spy navbar, responsive layouts, interactive modals/filters, zero console errors |
| **3. Authentication & Authorization** | Register, login, logout, Argon2 password hashing, JWT validation, RBAC (`Owner`, `Administrator`, `Manager`, `Employee`) enforced on backend | Auth pytest suite passing (valid/invalid login, expired JWT, 403 RBAC, registration validation) |
| **4. Database Design** | 16 normalized PostgreSQL tables + `pgvector` indexes + Alembic migrations + realistic initial seed CLI | Clean `alembic upgrade head`, constraints & FK integrity tests |
| **5. Inventory Backend** | CRUD, search, category/status filters, quantity sort, negative-stock prevention, atomic `stock_movements` audit log | Pytest transactional inventory & concurrency/negative-stock tests |
| **6. Supplier Backend** | Supplier profiles, contacts, `supplier_products` catalog, historical price tracking, supplier comparison APIs (extensible for future external APIs) | Pytest supplier CRUD, pricing & comparison tests |
| **7. Orders & Financials** | Order lifecycle, items, atomic material consumption (`SELECT FOR UPDATE` stock validation -> deduct -> `material_consumption` -> `stock_movements` -> status -> `financial_transactions`), P&L/cash/receivables/payables summary | Pytest atomic rollback & duplicate-deduction guard tests |
| **8. Employee Management** | Employee CRUD, departments, attendance check-in/out, working hours vs task completion metrics, monthly performance history linked to `users` | Pytest employee, attendance & performance tests |
| **9. AI Knowledge Centre (RAG)** | PDF/DOCX/TXT upload & validation, text extraction, chunking, embeddings in `pgvector`, RBAC-filtered similarity search, grounded LLM answers + citations | End-to-end upload -> chunk -> embed -> access-controlled retrieval tests |
| **10. Frontend–Backend Integration** | Connect all 7 HUD sections + Auth modal/gate to live `/api/v1/*` APIs; loading/error/empty states, validation, refresh-after-mutation; eliminate all hardcoded operational data | Full browser + API end-to-end CRUD verification across every button and form |
| **11. Analytics** | PostgreSQL-backed aggregations for revenue/expense/P&L, production, consumption, supplier spend, order trends & employee performance wired to Recharts | Analytics API accuracy tests + live Recharts verification (including empty-state handling) |
| **12. Automation Readiness (Deferred)** | Documented extension points, immutable audit tables, and approval workflow placeholders without autonomous money transfers | Architecture & schema reviewed for future LangGraph agents |
