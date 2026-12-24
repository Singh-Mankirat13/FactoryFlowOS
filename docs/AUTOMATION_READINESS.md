# Phase 12: Future AI Automation Readiness (Deferred Scope)

> **Status:** Architectural & Database Support Implemented — Autonomous Execution Intentionally Deferred.

FactoryFlow OS is architected so future LangGraph multi-agent workflows can automate workshop intelligence safely without compromising accounting integrity or financial controls.

## 1. Planned Future Agents (Not Active in v1)
1. **Inventory Monitoring Agent** — Detects low/critical stock trends and proposes draft purchase orders.
2. **Procurement Recommendation Agent** — Compares `supplier_products` & `supplier_price_history` to rank vendor restock quotes.
3. **Order Scheduling & BOM Agent** — Evaluates material availability before queuing production batches.
4. **Financial Anomaly & P&L Insight Agent** — Summarizes margin drift, overdue receivables, and cash burn from `financial_transactions`.
5. **Employee Performance Insight Agent** — Highlights quality yield drops and training needs (explicitly excluding raw hours bias).

## 2. Mandatory Guardrails & Extension Points Already Built
- **Audit Logging (`automation_audit_logs` table):** Every future agent action writes a structured proposal (`agent_name`, `action_type`, `proposed_payload`, `approval_status = 'pending_approval'`, `approved_by_user_id`, `executed_at`).
- **Controlled Tool Boundaries:** Agents must invoke existing service classes (`InventoryService`, `SupplierService`, `OrderService`, `EmployeeService`) — never raw SQL — ensuring row-level locking, Pydantic validation, and immutable `stock_movements` / `financial_transactions` ledger entries.
- **Human-in-the-Loop Approval:** Consequential actions (purchase orders, email notifications, bonus recommendations, payment settlements) require an explicit `Owner` or `Administrator` approval state transition (`pending_approval -> approved -> executed`).
- **Zero Automatic Money Transfers:** FactoryFlow OS contains **no** automated payment rail or autonomous bank transfer logic; approved supplier payments must be explicitly authorized and reconciled by a human operator.
