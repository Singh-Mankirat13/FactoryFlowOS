from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import hashlib
import math
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.models import (
    Attendance,
    AttendanceStatus,
    Department,
    Document,
    DocumentAccessScope,
    DocumentChunk,
    DocumentStatus,
    Employee,
    EmployeePerformance,
    FinancialTransaction,
    InventoryCategory,
    InventoryItem,
    MaterialConsumption,
    Order,
    OrderItem,
    OrderStatus,
    StockMovement,
    StockMovementType,
    Supplier,
    SupplierPriceHistory,
    SupplierProduct,
    TransactionDirection,
    TransactionType,
    User,
    UserRole,
)


def _deterministic_embedding(text: str, dims: int = settings.EMBEDDING_DIMENSIONS) -> list[float]:
    """Local normalized vector helper used for seeding offline sample chunks cleanly."""
    vec = [0.0] * dims
    tokens = [tok.strip(".,:;()[]{}").lower() for tok in text.split() if tok.strip()]
    if not tokens:
        vec[0] = 1.0
        return vec
    for tok in tokens:
        digest = hashlib.sha256(tok.encode("utf-8")).digest()
        idx = int.from_bytes(digest[:4], "big") % dims
        sign = 1.0 if digest[4] % 2 == 0 else -1.0
        vec[idx] += sign
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def seed_development_data(db: Session) -> dict[str, int]:
    """Idempotently populate development data when core operational tables are empty."""
    existing_cat = db.execute(select(InventoryCategory.id)).first()
    if existing_cat is not None:
        return {"seeded": 0}

    now = datetime.now(timezone.utc)

    # 1. Seed initial demo users across all 4 RBAC roles (only if missing)
    demo_users_spec = [
        ("owner@factoryflow.io", "Vikram Singh (Owner)", "FactoryOwner2026!", UserRole.OWNER),
        ("admin@factoryflow.io", "Priya Nair (Admin)", "FactoryAdmin2026!", UserRole.ADMINISTRATOR),
        ("manager@factoryflow.io", "Elena Kovacs (Manager)", "FactoryMgr2026!", UserRole.MANAGER),
        ("operator@factoryflow.io", "Ronan Vance (Operator)", "FactoryEmp2026!", UserRole.EMPLOYEE),
    ]
    users_by_email: dict[str, User] = {}
    for email, name, pw, role in demo_users_spec:
        u = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
        if u is None:
            u = User(email=email, full_name=name, hashed_password=hash_password(pw), role=role)
            db.add(u)
            db.flush()
        users_by_email[email] = u

    # 2. Seed Departments
    dept_specs = [
        ("CHASSIS", "Chassis & Structural", "Robotic frame welding and dimensional alignment"),
        ("POWERTRAIN", "Powertrain & CNC", "CNC machining and crate engine assembly"),
        ("BRAKING", "Braking & Suspension", "Hydraulic caliper, ABS, and coilover assembly"),
        ("ELECTRICAL", "Electrical & Harness", "CAN-FD ECU flashing and main loom routing"),
        ("QA", "Quality Assurance", "ISO 9001 metrology and road-load validation"),
        ("LOGISTICS", "Logistics & Stores", "Receiving, bay kitting, and dispatch"),
    ]
    depts: dict[str, Department] = {}
    for code, name, desc in dept_specs:
        d = Department(code=code, name=name, description=desc)
        db.add(d)
        db.flush()
        depts[code] = d

    # 3. Seed Employees (linked to user accounts where applicable)
    emp_specs = [
        ("FF-101", "CHASSIS", "Elena Kovacs", "Lead Chassis Engineer", Decimal("48.00"), users_by_email["manager@factoryflow.io"].id, AttendanceStatus.PRESENT, Decimal("164.0"), 38, 37, Decimal("99.2"), Decimal("97.4")),
        ("FF-104", "QA", "Mina Sato", "Senior QA Inspector", Decimal("44.00"), None, AttendanceStatus.PRESENT, Decimal("156.0"), 44, 43, Decimal("99.6"), Decimal("98.1")),
        ("FF-112", "POWERTRAIN", "Ronan Vance", "Powertrain Technician", Decimal("34.00"), users_by_email["operator@factoryflow.io"].id, AttendanceStatus.PRESENT, Decimal("182.0"), 36, 31, Decimal("94.8"), Decimal("88.5")),
        ("FF-119", "ELECTRICAL", "Dev Chen", "ECU & Harness Specialist", Decimal("41.00"), None, AttendanceStatus.PRESENT, Decimal("160.0"), 32, 31, Decimal("98.4"), Decimal("96.8")),
        ("FF-126", "LOGISTICS", "Arjun Mehta", "Materials Coordinator", Decimal("31.00"), None, AttendanceStatus.LATE, Decimal("152.0"), 40, 36, Decimal("97.1"), Decimal("91.0")),
    ]
    for code, dcode, name, title, rate, uid, att_status, hrs, assigned, done, yield_pct, ontime_pct in emp_specs:
        emp = Employee(
            employee_code=code,
            user_id=uid,
            department_id=depts[dcode].id,
            full_name=name,
            role_title=title,
            hourly_rate=rate,
            hire_date=date(2024, 3, 15),
        )
        db.add(emp)
        db.flush()

        db.add(
            Attendance(
                employee_id=emp.id,
                work_date=date(2026, 12, 24),
                status=att_status,
                check_in_at=now - timedelta(hours=5),
                hours_worked=Decimal("8.00"),
                notes="Seeded shift record",
            )
        )

        comp_rate = (Decimal(done) / Decimal(assigned) * Decimal("100")) if assigned else Decimal("0")
        score = (comp_rate * Decimal("0.40") + yield_pct * Decimal("0.35") + ontime_pct * Decimal("0.25")).quantize(Decimal("0.01"))
        for idx, m_str in enumerate(["2026-09", "2026-10", "2026-11", "2026-12"]):
            adj = Decimal(3 - idx)
            db.add(
                EmployeePerformance(
                    employee_id=emp.id,
                    period_month=m_str,
                    tasks_assigned=assigned,
                    tasks_completed=max(1, done - (3 - idx)),
                    defect_free_yield=max(Decimal("85.00"), yield_pct - adj),
                    on_time_rate=max(Decimal("82.00"), ontime_pct - adj),
                    hours_logged=hrs,
                    output_score=max(Decimal("75.00"), score - adj),
                    reviewer_notes="Balanced output evaluation",
                )
            )

    # 4. Seed Inventory Categories & SKUs
    cat_names = [
        "Powertrain & Engine",
        "Chassis & Structural",
        "Braking & Suspension",
        "Electrical & Harness",
        "Coatings & Welding",
    ]
    cats: dict[str, InventoryCategory] = {}
    for cname in cat_names:
        c = InventoryCategory(name=cname, description=f"{cname} manufacturing components")
        db.add(c)
        db.flush()
        cats[cname] = c

    inv_specs = [
        ("PT-CRK-402", "Forged Billet Crankshaft V6", "Powertrain & Engine", 42, 20, 10, "pcs", Decimal("485.00"), "BAY-A2-R04"),
        ("CH-FRM-118", "Hydroformed Steel Chassis Rail", "Chassis & Structural", 14, 24, 15, "pcs", Decimal("310.00"), "BAY-B1-R01"),
        ("BR-CAL-880", "6-Piston Carbon-Ceramic Caliper Set", "Braking & Suspension", 19, 22, 8, "sets", Decimal("640.00"), "BAY-C3-R09"),
        ("EL-ECU-910", "Automotive CAN-FD Control Unit", "Electrical & Harness", 6, 18, 10, "units", Decimal("520.00"), "ESD-SAFE-02"),
        ("CW-WLD-055", "ER70S-6 Robotic MIG Wire Spool (15kg)", "Coatings & Welding", 88, 30, 12, "spools", Decimal("64.50"), "BAY-W1-R02"),
        ("BR-ABS-215", "Dual-Channel Wheel Speed Sensor", "Braking & Suspension", 125, 40, 15, "pcs", Decimal("38.00"), "BAY-C1-R12"),
        ("PT-TRB-307", "Twin-Scroll Variable Turbo Actuator", "Powertrain & Engine", 11, 15, 6, "units", Decimal("410.00"), "BAY-A4-R07"),
        ("EL-HRN-712", "High-Temp Main Cabin Wiring Loom", "Electrical & Harness", 33, 16, 8, "sets", Decimal("275.00"), "BAY-E2-R03"),
    ]
    inv_map: dict[str, InventoryItem] = {}
    owner_id = users_by_email["owner@factoryflow.io"].id
    for sku, name, cname, qty, reord, crit, unit, cost, loc in inv_specs:
        item = InventoryItem(
            sku=sku,
            name=name,
            category_id=cats[cname].id,
            quantity=qty,
            reorder_level=reord,
            critical_level=crit,
            unit=unit,
            unit_cost=cost,
            location=loc,
        )
        db.add(item)
        db.flush()
        inv_map[sku] = item
        db.add(
            StockMovement(
                inventory_id=item.id,
                performed_by_user_id=owner_id,
                movement_type=StockMovementType.INITIAL,
                quantity_delta=qty,
                balance_after=qty,
                reference_code="INIT-DEV-SEED",
                notes="Initial workshop stock baseline",
            )
        )

    # 5. Seed Suppliers & Supplier Products
    sup1 = Supplier(
        code="SUP-KRUPP-01",
        name="Apex Metallurgy & Forgings GmbH",
        region="Stuttgart, DE",
        contact_name="Lukas Weber",
        contact_email="l.weber@apexmetallurgy.example",
        contact_phone="+49 711 555 0194",
        lead_time_days=6,
        on_time_rate=Decimal("97.40"),
        defect_rate=Decimal("0.40"),
        payment_terms="Net 30",
        status="Preferred",
    )
    sup2 = Supplier(
        code="SUP-NIPPON-02",
        name="Kuroda Precision Braking Systems",
        region="Nagoya, JP",
        contact_name="Haruto Tanaka",
        contact_email="htanaka@kurodabrake.example",
        contact_phone="+81 52 555 0821",
        lead_time_days=9,
        on_time_rate=Decimal("98.80"),
        defect_rate=Decimal("0.20"),
        payment_terms="Net 45",
        status="Preferred",
    )
    sup3 = Supplier(
        code="SUP-VOLT-03",
        name="Nordic Silicon & Harness Tech",
        region="Gothenburg, SE",
        contact_name="Astrid Lindqvist",
        contact_email="astrid@nordicsilicon.example",
        contact_phone="+46 31 555 0440",
        lead_time_days=11,
        on_time_rate=Decimal("92.10"),
        defect_rate=Decimal("0.90"),
        payment_terms="Net 30",
        status="Active",
    )
    sup4 = Supplier(
        code="SUP-LINDE-04",
        name="Titan Arc & Surface Consumables",
        region="Detroit, US",
        contact_name="Marcus Vance",
        contact_email="mvance@titanarc.example",
        contact_phone="+1 313 555 0177",
        lead_time_days=4,
        on_time_rate=Decimal("95.60"),
        defect_rate=Decimal("0.50"),
        payment_terms="Net 15",
        status="Active",
    )
    db.add_all([sup1, sup2, sup3, sup4])
    db.flush()

    sp_specs = [
        (sup1, "PT-CRK-402", "APX-CRK-402", Decimal("485.00"), 10, [Decimal("495.00"), Decimal("488.00"), Decimal("485.00")]),
        (sup1, "CH-FRM-118", "APX-FRM-118", Decimal("310.00"), 12, [Decimal("305.00"), Decimal("312.00"), Decimal("310.00")]),
        (sup2, "BR-CAL-880", "KRD-CAL-880", Decimal("640.00"), 8, [Decimal("660.00"), Decimal("645.00"), Decimal("640.00")]),
        (sup2, "BR-ABS-215", "KRD-ABS-215", Decimal("38.00"), 25, [Decimal("41.00"), Decimal("39.00"), Decimal("38.00")]),
        (sup3, "EL-ECU-910", "NRD-ECU-910", Decimal("520.00"), 10, [Decimal("505.00"), Decimal("518.00"), Decimal("520.00")]),
        (sup3, "EL-HRN-712", "NRD-HRN-712", Decimal("275.00"), 8, [Decimal("285.00"), Decimal("275.00")]),
        (sup4, "CW-WLD-055", "TTN-WLD-055", Decimal("64.50"), 20, [Decimal("68.00"), Decimal("66.00"), Decimal("64.50")]),
        (sup4, "CH-FRM-118", "TTN-FRM-118", Decimal("324.00"), 8, [Decimal("329.00"), Decimal("324.00")]),
    ]
    for sup, sku, ssku, price, moq, hist in sp_specs:
        sp = SupplierProduct(
            supplier_id=sup.id,
            inventory_id=inv_map[sku].id,
            supplier_sku=ssku,
            unit_price=price,
            min_order_qty=moq,
        )
        db.add(sp)
        db.flush()
        for offset, hp in enumerate(hist):
            db.add(
                SupplierPriceHistory(
                    supplier_product_id=sp.id,
                    unit_price=hp,
                    recorded_at=now - timedelta(days=(len(hist) - offset) * 20),
                    notes="Historical supplier quote",
                )
            )

    # 6. Seed Historical Orders, Consumption & Financial Ledger
    ord1 = Order(
        order_number="ORD-2026-0419",
        customer_name="Vanguard EV Motorsport Ltd.",
        status=OrderStatus.IN_PRODUCTION,
        total_revenue=Decimal("68400.00"),
        material_cost=Decimal("9280.00"),
        labor_overhead=Decimal("9800.00"),
        materials_consumed_at=now - timedelta(days=1),
        created_by_user_id=owner_id,
    )
    ord2 = Order(
        order_number="ORD-2026-0418",
        customer_name="Atlas Fleet Commercial Vehicles",
        status=OrderStatus.COMPLETED,
        total_revenue=Decimal("42500.00"),
        material_cost=Decimal("3874.00"),
        labor_overhead=Decimal("6100.00"),
        materials_consumed_at=now - timedelta(days=3),
        created_by_user_id=owner_id,
    )
    ord3 = Order(
        order_number="ORD-2026-0417",
        customer_name="Meridian Powertrain OEM",
        status=OrderStatus.COMPLETED,
        total_revenue=Decimal("54000.00"),
        material_cost=Decimal("5370.00"),
        labor_overhead=Decimal("7400.00"),
        materials_consumed_at=now - timedelta(days=6),
        created_by_user_id=owner_id,
    )
    ord4 = Order(
        order_number="ORD-2026-0416",
        customer_name="Borealis Autonomous Logistics",
        status=OrderStatus.PENDING,
        total_revenue=Decimal("19600.00"),
        material_cost=Decimal("0.00"),
        labor_overhead=Decimal("2300.00"),
        created_by_user_id=owner_id,
    )
    db.add_all([ord1, ord2, ord3, ord4])
    db.flush()

    db.add_all([
        OrderItem(order_id=ord1.id, product_name="GT-R4 Rolling Chassis Assembly", quantity=8, unit_price=Decimal("8550.00"), line_total=Decimal("68400.00")),
        OrderItem(order_id=ord2.id, product_name="HD-500 Ladder Frame & Axle Subframe", quantity=5, unit_price=Decimal("8500.00"), line_total=Decimal("42500.00")),
        OrderItem(order_id=ord3.id, product_name="V6 Twin-Scroll Crate Engine Module", quantity=6, unit_price=Decimal("9000.00"), line_total=Decimal("54000.00")),
        OrderItem(order_id=ord4.id, product_name="Autonomous Brake-By-Wire Pod", quantity=4, unit_price=Decimal("4900.00"), line_total=Decimal("19600.00")),
    ])

    db.add_all([
        MaterialConsumption(order_id=ord1.id, inventory_id=inv_map["EL-ECU-910"].id, quantity_used=8, unit_cost_snapshot=Decimal("520.00"), total_cost=Decimal("4160.00")),
        MaterialConsumption(order_id=ord1.id, inventory_id=inv_map["BR-CAL-880"].id, quantity_used=8, unit_cost_snapshot=Decimal("640.00"), total_cost=Decimal("5120.00")),
        MaterialConsumption(order_id=ord2.id, inventory_id=inv_map["CH-FRM-118"].id, quantity_used=10, unit_cost_snapshot=Decimal("310.00"), total_cost=Decimal("3100.00")),
        MaterialConsumption(order_id=ord2.id, inventory_id=inv_map["CW-WLD-055"].id, quantity_used=12, unit_cost_snapshot=Decimal("64.50"), total_cost=Decimal("774.00")),
        MaterialConsumption(order_id=ord3.id, inventory_id=inv_map["PT-CRK-402"].id, quantity_used=6, unit_cost_snapshot=Decimal("485.00"), total_cost=Decimal("2910.00")),
        MaterialConsumption(order_id=ord3.id, inventory_id=inv_map["PT-TRB-307"].id, quantity_used=6, unit_cost_snapshot=Decimal("410.00"), total_cost=Decimal("2460.00")),
    ])

    db.add_all([
        FinancialTransaction(transaction_type=TransactionType.CAPITAL_INFLOW, direction=TransactionDirection.INFLOW, amount=Decimal("350000.00"), is_settled=True, category="Operating Capital", description="Initial workshop operating reserve", reference_code="CAP-OPEN-2026", recorded_by_user_id=owner_id, occurred_at=now - timedelta(days=45)),
        FinancialTransaction(transaction_type=TransactionType.REVENUE, direction=TransactionDirection.INFLOW, amount=Decimal("42500.00"), is_settled=True, category="Production Order", description="Settled invoice for Atlas Fleet", reference_code="ORD-2026-0418", order_id=ord2.id, recorded_by_user_id=owner_id, occurred_at=now - timedelta(days=3)),
        FinancialTransaction(transaction_type=TransactionType.REVENUE, direction=TransactionDirection.INFLOW, amount=Decimal("54000.00"), is_settled=True, category="Production Order", description="Settled invoice for Meridian OEM", reference_code="ORD-2026-0417", order_id=ord3.id, recorded_by_user_id=owner_id, occurred_at=now - timedelta(days=6)),
        FinancialTransaction(transaction_type=TransactionType.RECEIVABLE, direction=TransactionDirection.INFLOW, amount=Decimal("68400.00"), is_settled=False, category="Accounts Receivable", description="Pending invoice for Vanguard EV", reference_code="ORD-2026-0419", order_id=ord1.id, recorded_by_user_id=owner_id, occurred_at=now - timedelta(days=1)),
        FinancialTransaction(transaction_type=TransactionType.EXPENSE, direction=TransactionDirection.OUTFLOW, amount=Decimal("23300.00"), is_settled=True, category="Direct Labor & Overhead", description="Monthly floor production overhead", reference_code="EXP-OH-2026-12", recorded_by_user_id=owner_id, occurred_at=now - timedelta(days=2)),
        FinancialTransaction(transaction_type=TransactionType.PAYABLE, direction=TransactionDirection.OUTFLOW, amount=Decimal("39450.00"), is_settled=False, category="Supplier Payable", description="Apex Metallurgy Net-30 batch invoice", reference_code="AP-KRUPP-881", supplier_id=sup1.id, recorded_by_user_id=owner_id, occurred_at=now - timedelta(days=2)),
    ])

    # 7. Seed Sample RAG Document & pgvector chunks
    sample_dir = Path(settings.UPLOAD_DIR)
    sample_dir.mkdir(parents=True, exist_ok=True)
    sop_path = sample_dir / "SOP-04_Robotic_Chassis_Weld_Torque.txt"
    sop_text = (
        "Section 3.2 Robotic Chassis Rail Welding: Use ER70S-6 1.2mm wire with 82% Ar / 18% CO2 "
        "shielding gas regulated at 18 to 20 L/min. Verify primary fixture clamp bolts are torqued "
        "to 68 Nm +/- 3 Nm before arc ignition. Post-weld laser datum checks must remain within +/- 0.35 mm."
    )
    sop_path.write_text(sop_text, encoding="utf-8")

    doc = Document(
        filename="SOP-04_Robotic_Chassis_Weld_Torque.txt",
        file_format="TXT",
        file_size_bytes=len(sop_text.encode("utf-8")),
        storage_path=str(sop_path),
        access_scope=DocumentAccessScope.ALL_STAFF,
        status=DocumentStatus.INDEXED,
        chunk_count=1,
        uploaded_by_user_id=owner_id,
        department_id=depts["CHASSIS"].id,
    )
    db.add(doc)
    db.flush()
    db.add(
        DocumentChunk(
            document_id=doc.id,
            chunk_index=0,
            section_label="Section 3.2",
            content=sop_text,
            embedding=_deterministic_embedding(sop_text),
        )
    )

    db.commit()
    return {"seeded": 1}


if __name__ == "__main__":
    from app.db.session import SessionLocal

    with SessionLocal() as session:
        res = seed_development_data(session)
        print("FactoryFlow seed result:", res)
