from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import InventoryCategory, User, UserRole


def seed_development_data(db: Session) -> dict[str, int]:
    """Idempotently ensure Manager, Owner, and baseline workshop categories exist."""
    created_users = 0
    for email, name, pw, role in [
        ("owner@factoryflow.io", "Vikram Singh", "FactoryOwner2026!", UserRole.OWNER),
        ("manager@factoryflow.io", "Elena Kovacs", "FactoryMgr2026!", UserRole.MANAGER),
    ]:
        if db.execute(select(User).where(User.email == email)).scalar_one_or_none() is None:
            db.add(User(email=email, full_name=name, hashed_password=hash_password(pw), role=role))
            created_users += 1

    created_cats = 0
    for cname in [
        "Powertrain & Engine",
        "Chassis & Structural",
        "Braking & Suspension",
        "Electrical & Harness",
        "Coatings & Welding",
    ]:
        if (
            db.execute(select(InventoryCategory).where(InventoryCategory.name == cname)).scalar_one_or_none()
            is None
        ):
            db.add(InventoryCategory(name=cname, description=f"{cname} materials"))
            created_cats += 1

    db.commit()
    return {"created_users": created_users, "created_categories": created_cats}


if __name__ == "__main__":
    from app.db.session import SessionLocal

    with SessionLocal() as session:
        print("FactoryFlow seed result:", seed_development_data(session))
