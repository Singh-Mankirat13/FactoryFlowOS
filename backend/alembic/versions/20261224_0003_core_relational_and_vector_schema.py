"""Create full relational and pgvector schema for FactoryFlow OS

Revision ID: 20261224_0003
Revises: 20261224_0002
Create Date: 2026-12-24 08:32:00

"""
from typing import Sequence, Union

from alembic import op
import pgvector.sqlalchemy
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20261224_0003"
down_revision: Union[str, None] = "20261224_0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'attendance_status_enum') THEN
                CREATE TYPE attendance_status_enum AS ENUM ('Present', 'Late', 'Leave', 'Absent');
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'stock_movement_type_enum') THEN
                CREATE TYPE stock_movement_type_enum AS ENUM ('INITIAL', 'RESTOCK', 'CONSUMPTION', 'ADJUSTMENT');
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'order_status_enum') THEN
                CREATE TYPE order_status_enum AS ENUM ('Pending', 'In Production', 'Completed', 'Cancelled');
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'transaction_type_enum') THEN
                CREATE TYPE transaction_type_enum AS ENUM ('REVENUE', 'EXPENSE', 'RECEIVABLE', 'PAYABLE', 'CAPITAL_INFLOW');
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'transaction_direction_enum') THEN
                CREATE TYPE transaction_direction_enum AS ENUM ('INFLOW', 'OUTFLOW');
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'document_access_scope_enum') THEN
                CREATE TYPE document_access_scope_enum AS ENUM ('All Staff', 'Managers+', 'Owner / Admin');
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'document_status_enum') THEN
                CREATE TYPE document_status_enum AS ENUM ('Pending', 'Processing', 'Indexed', 'Failed');
            END IF;
        END$$;
        """
    )

    attendance_enum = postgresql.ENUM("Present", "Late", "Leave", "Absent", name="attendance_status_enum", create_type=False)
    movement_enum = postgresql.ENUM("INITIAL", "RESTOCK", "CONSUMPTION", "ADJUSTMENT", name="stock_movement_type_enum", create_type=False)
    order_enum = postgresql.ENUM("Pending", "In Production", "Completed", "Cancelled", name="order_status_enum", create_type=False)
    tx_type_enum = postgresql.ENUM("REVENUE", "EXPENSE", "RECEIVABLE", "PAYABLE", "CAPITAL_INFLOW", name="transaction_type_enum", create_type=False)
    tx_dir_enum = postgresql.ENUM("INFLOW", "OUTFLOW", name="transaction_direction_enum", create_type=False)
    doc_scope_enum = postgresql.ENUM("All Staff", "Managers+", "Owner / Admin", name="document_access_scope_enum", create_type=False)
    doc_status_enum = postgresql.ENUM("Pending", "Processing", "Indexed", "Failed", name="document_status_enum", create_type=False)

    op.create_table(
        "departments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("code", name="uq_departments_code"),
        sa.UniqueConstraint("name", name="uq_departments_name"),
    )
    op.create_index("ix_departments_code", "departments", ["code"], unique=True)

    op.create_table(
        "employees",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("employee_code", sa.String(length=32), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("department_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("role_title", sa.String(length=120), nullable=False),
        sa.Column("hourly_rate", sa.Numeric(10, 2), nullable=False, server_default="32.00"),
        sa.Column("hire_date", sa.Date(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("employee_code", name="uq_employees_code"),
        sa.UniqueConstraint("user_id", name="uq_employees_user_id"),
    )
    op.create_index("ix_employees_department_id", "employees", ["department_id"])

    op.create_table(
        "attendance",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("employee_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("employees.id", ondelete="CASCADE"), nullable=False),
        sa.Column("work_date", sa.Date(), nullable=False),
        sa.Column("status", attendance_enum, nullable=False, server_default="Present"),
        sa.Column("check_in_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("check_out_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("hours_worked", sa.Numeric(5, 2), nullable=False, server_default="0.00"),
        sa.Column("notes", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("employee_id", "work_date", name="uq_attendance_employee_date"),
        sa.CheckConstraint("hours_worked >= 0 AND hours_worked <= 24", name="ck_attendance_hours_range"),
    )
    op.create_index("ix_attendance_employee_id", "attendance", ["employee_id"])
    op.create_index("ix_attendance_work_date", "attendance", ["work_date"])

    op.create_table(
        "employee_performance",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("employee_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("employees.id", ondelete="CASCADE"), nullable=False),
        sa.Column("period_month", sa.String(length=7), nullable=False),
        sa.Column("tasks_assigned", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("tasks_completed", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("defect_free_yield", sa.Numeric(5, 2), nullable=False, server_default="100.00"),
        sa.Column("on_time_rate", sa.Numeric(5, 2), nullable=False, server_default="100.00"),
        sa.Column("hours_logged", sa.Numeric(6, 2), nullable=False, server_default="0.00"),
        sa.Column("output_score", sa.Numeric(5, 2), nullable=False, server_default="0.00"),
        sa.Column("reviewer_notes", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("employee_id", "period_month", name="uq_employee_perf_month"),
        sa.CheckConstraint("tasks_assigned >= 0", name="ck_perf_tasks_assigned_nonneg"),
        sa.CheckConstraint("tasks_completed >= 0 AND tasks_completed <= tasks_assigned", name="ck_perf_tasks_completed_valid"),
        sa.CheckConstraint("defect_free_yield >= 0 AND defect_free_yield <= 100", name="ck_perf_yield_pct"),
        sa.CheckConstraint("on_time_rate >= 0 AND on_time_rate <= 100", name="ck_perf_ontime_pct"),
        sa.CheckConstraint("hours_logged >= 0", name="ck_perf_hours_nonneg"),
    )
    op.create_index("ix_employee_performance_employee_id", "employee_performance", ["employee_id"])
    op.create_index("ix_employee_performance_period_month", "employee_performance", ["period_month"])

    op.create_table(
        "inventory_categories",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("description", sa.String(length=300), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("name", name="uq_inventory_categories_name"),
    )

    op.create_table(
        "inventory",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("sku", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("category_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("inventory_categories.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("reorder_level", sa.Integer(), nullable=False, server_default="10"),
        sa.Column("critical_level", sa.Integer(), nullable=False, server_default="5"),
        sa.Column("unit", sa.String(length=32), nullable=False, server_default="pcs"),
        sa.Column("unit_cost", sa.Numeric(14, 2), nullable=False, server_default="0.00"),
        sa.Column("location", sa.String(length=64), nullable=False, server_default="MAIN-BAY"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("sku", name="uq_inventory_sku"),
        sa.CheckConstraint("quantity >= 0", name="ck_inventory_quantity_nonneg"),
        sa.CheckConstraint("reorder_level >= 0", name="ck_inventory_reorder_nonneg"),
        sa.CheckConstraint("critical_level >= 0", name="ck_inventory_critical_nonneg"),
        sa.CheckConstraint("unit_cost >= 0", name="ck_inventory_unit_cost_nonneg"),
    )
    op.create_index("ix_inventory_sku", "inventory", ["sku"], unique=True)
    op.create_index("ix_inventory_name", "inventory", ["name"])
    op.create_index("ix_inventory_quantity", "inventory", ["quantity"])
    op.create_index("ix_inventory_category_quantity", "inventory", ["category_id", "quantity"])

    op.create_table(
        "suppliers",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("code", sa.String(length=48), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("region", sa.String(length=120), nullable=False),
        sa.Column("contact_name", sa.String(length=120), nullable=False),
        sa.Column("contact_email", sa.String(length=255), nullable=False),
        sa.Column("contact_phone", sa.String(length=64), nullable=False, server_default=""),
        sa.Column("lead_time_days", sa.Integer(), nullable=False, server_default="7"),
        sa.Column("on_time_rate", sa.Numeric(5, 2), nullable=False, server_default="95.00"),
        sa.Column("defect_rate", sa.Numeric(5, 2), nullable=False, server_default="0.50"),
        sa.Column("payment_terms", sa.String(length=64), nullable=False, server_default="Net 30"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="Active"),
        sa.Column("external_vendor_id", sa.String(length=120), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("code", name="uq_suppliers_code"),
        sa.CheckConstraint("lead_time_days >= 0", name="ck_supplier_lead_time_nonneg"),
        sa.CheckConstraint("on_time_rate >= 0 AND on_time_rate <= 100", name="ck_supplier_ontime_pct"),
        sa.CheckConstraint("defect_rate >= 0 AND defect_rate <= 100", name="ck_supplier_defect_pct"),
    )
    op.create_index("ix_suppliers_code", "suppliers", ["code"], unique=True)
    op.create_index("ix_suppliers_name", "suppliers", ["name"])

    op.create_table(
        "supplier_products",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("supplier_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("suppliers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("inventory_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("inventory.id", ondelete="CASCADE"), nullable=False),
        sa.Column("supplier_sku", sa.String(length=80), nullable=False),
        sa.Column("unit_price", sa.Numeric(14, 2), nullable=False),
        sa.Column("min_order_qty", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("lead_time_days", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("supplier_id", "inventory_id", name="uq_supplier_inventory"),
        sa.CheckConstraint("unit_price >= 0", name="ck_supplier_product_price_nonneg"),
        sa.CheckConstraint("min_order_qty >= 1", name="ck_supplier_product_moq_pos"),
    )
    op.create_index("ix_supplier_products_supplier_id", "supplier_products", ["supplier_id"])
    op.create_index("ix_supplier_products_inventory_id", "supplier_products", ["inventory_id"])

    op.create_table(
        "supplier_price_history",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("supplier_product_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("supplier_products.id", ondelete="CASCADE"), nullable=False),
        sa.Column("unit_price", sa.Numeric(14, 2), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("notes", sa.String(length=255), nullable=True),
        sa.CheckConstraint("unit_price >= 0", name="ck_price_history_nonneg"),
    )
    op.create_index("ix_supplier_price_history_sp_id", "supplier_price_history", ["supplier_product_id"])

    op.create_table(
        "orders",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("order_number", sa.String(length=48), nullable=False),
        sa.Column("customer_name", sa.String(length=200), nullable=False),
        sa.Column("status", order_enum, nullable=False, server_default="Pending"),
        sa.Column("total_revenue", sa.Numeric(14, 2), nullable=False, server_default="0.00"),
        sa.Column("material_cost", sa.Numeric(14, 2), nullable=False, server_default="0.00"),
        sa.Column("labor_overhead", sa.Numeric(14, 2), nullable=False, server_default="0.00"),
        sa.Column("materials_consumed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("order_number", name="uq_orders_order_number"),
        sa.CheckConstraint("total_revenue >= 0", name="ck_order_revenue_nonneg"),
        sa.CheckConstraint("material_cost >= 0", name="ck_order_material_cost_nonneg"),
        sa.CheckConstraint("labor_overhead >= 0", name="ck_order_labor_nonneg"),
    )
    op.create_index("ix_orders_order_number", "orders", ["order_number"], unique=True)
    op.create_index("ix_orders_status", "orders", ["status"])

    op.create_table(
        "order_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("orders.id", ondelete="CASCADE"), nullable=False),
        sa.Column("product_name", sa.String(length=200), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_price", sa.Numeric(14, 2), nullable=False),
        sa.Column("line_total", sa.Numeric(14, 2), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("quantity >= 1", name="ck_order_item_qty_pos"),
        sa.CheckConstraint("unit_price >= 0", name="ck_order_item_price_nonneg"),
    )
    op.create_index("ix_order_items_order_id", "order_items", ["order_id"])

    op.create_table(
        "material_consumption",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("orders.id", ondelete="CASCADE"), nullable=False),
        sa.Column("inventory_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("inventory.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("quantity_used", sa.Integer(), nullable=False),
        sa.Column("unit_cost_snapshot", sa.Numeric(14, 2), nullable=False),
        sa.Column("total_cost", sa.Numeric(14, 2), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("order_id", "inventory_id", name="uq_consumption_order_inventory"),
        sa.CheckConstraint("quantity_used >= 1", name="ck_consumption_qty_pos"),
        sa.CheckConstraint("unit_cost_snapshot >= 0", name="ck_consumption_unit_cost_nonneg"),
        sa.CheckConstraint("total_cost >= 0", name="ck_consumption_total_cost_nonneg"),
    )
    op.create_index("ix_material_consumption_order_id", "material_consumption", ["order_id"])

    op.create_table(
        "stock_movements",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("inventory_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("inventory.id", ondelete="CASCADE"), nullable=False),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("orders.id", ondelete="SET NULL"), nullable=True),
        sa.Column("performed_by_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("movement_type", movement_enum, nullable=False),
        sa.Column("quantity_delta", sa.Integer(), nullable=False),
        sa.Column("balance_after", sa.Integer(), nullable=False),
        sa.Column("reference_code", sa.String(length=100), nullable=False),
        sa.Column("notes", sa.String(length=300), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("balance_after >= 0", name="ck_stock_movement_balance_nonneg"),
    )
    op.create_index("ix_stock_movements_inventory_id", "stock_movements", ["inventory_id"])
    op.create_index("ix_stock_movements_created_at", "stock_movements", ["created_at"])

    op.create_table(
        "financial_transactions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("transaction_type", tx_type_enum, nullable=False),
        sa.Column("direction", tx_dir_enum, nullable=False),
        sa.Column("amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("is_settled", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("category", sa.String(length=80), nullable=False, server_default="Operations"),
        sa.Column("description", sa.String(length=300), nullable=False),
        sa.Column("reference_code", sa.String(length=100), nullable=False),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("orders.id", ondelete="SET NULL"), nullable=True),
        sa.Column("supplier_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("suppliers.id", ondelete="SET NULL"), nullable=True),
        sa.Column("recorded_by_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("amount >= 0", name="ck_fin_tx_amount_nonneg"),
    )
    op.create_index("ix_financial_transactions_type", "financial_transactions", ["transaction_type"])
    op.create_index("ix_financial_transactions_occurred_at", "financial_transactions", ["occurred_at"])

    op.create_table(
        "documents",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("file_format", sa.String(length=16), nullable=False),
        sa.Column("file_size_bytes", sa.Integer(), nullable=False),
        sa.Column("storage_path", sa.String(length=500), nullable=False),
        sa.Column("access_scope", doc_scope_enum, nullable=False, server_default="All Staff"),
        sa.Column("status", doc_status_enum, nullable=False, server_default="Pending"),
        sa.Column("chunk_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error_message", sa.String(length=500), nullable=True),
        sa.Column("uploaded_by_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("department_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("departments.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("file_size_bytes >= 0", name="ck_document_size_nonneg"),
        sa.CheckConstraint("chunk_count >= 0", name="ck_document_chunk_count_nonneg"),
    )
    op.create_index("ix_documents_access_scope", "documents", ["access_scope"])
    op.create_index("ix_documents_status", "documents", ["status"])

    op.create_table(
        "document_chunks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("section_label", sa.String(length=120), nullable=False, server_default="Section"),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("embedding", pgvector.sqlalchemy.Vector(dim=384), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_document_chunks_document_id", "document_chunks", ["document_id"])
    op.execute(
        "CREATE INDEX ix_document_chunks_embedding_cosine ON document_chunks "
        "USING hnsw (embedding vector_cosine_ops);"
    )

    op.create_table(
        "automation_audit_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("agent_name", sa.String(length=100), nullable=False),
        sa.Column("action_type", sa.String(length=100), nullable=False),
        sa.Column("approval_status", sa.String(length=32), nullable=False, server_default="pending_approval"),
        sa.Column("proposed_payload", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("approved_by_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("executed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_automation_audit_logs_status", "automation_audit_logs", ["approval_status"])


def downgrade() -> None:
    op.drop_table("automation_audit_logs")
    op.drop_index("ix_document_chunks_embedding_cosine", table_name="document_chunks")
    op.drop_table("document_chunks")
    op.drop_table("documents")
    op.drop_table("financial_transactions")
    op.drop_table("stock_movements")
    op.drop_table("material_consumption")
    op.drop_table("order_items")
    op.drop_table("orders")
    op.drop_table("supplier_price_history")
    op.drop_table("supplier_products")
    op.drop_table("suppliers")
    op.drop_table("inventory")
    op.drop_table("inventory_categories")
    op.drop_table("employee_performance")
    op.drop_table("attendance")
    op.drop_table("employees")
    op.drop_table("departments")

    for enum_name in [
        "document_status_enum",
        "document_access_scope_enum",
        "transaction_direction_enum",
        "transaction_type_enum",
        "order_status_enum",
        "stock_movement_type_enum",
        "attendance_status_enum",
    ]:
        op.execute(f"DROP TYPE IF EXISTS {enum_name}")
