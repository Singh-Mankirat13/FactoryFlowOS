from typing import Optional
import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models.department import Attendance, Department, Employee, EmployeePerformance


class EmployeeRepository:
    """Data-access layer for departments, employees, attendance, and performance records."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def list_departments_with_counts(self) -> list[tuple[Department, int]]:
        stmt = (
            select(Department, func.count(Employee.id))
            .outerjoin(Employee, Employee.department_id == Department.id)
            .group_by(Department.id)
            .order_by(Department.name.asc())
        )
        return list(self.db.execute(stmt).all())

    def get_department(self, department_id: uuid.UUID) -> Optional[Department]:
        return self.db.get(Department, department_id)

    def get_department_by_code(self, code: str) -> Optional[Department]:
        return self.db.execute(
            select(Department).where(Department.code == code.strip().upper())
        ).scalar_one_or_none()

    def get_by_id(self, employee_id: uuid.UUID) -> Optional[Employee]:
        stmt = (
            select(Employee)
            .options(
                selectinload(Employee.department),
                selectinload(Employee.attendance_records),
                selectinload(Employee.performance_records),
            )
            .where(Employee.id == employee_id)
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def get_by_user_id(self, user_id: uuid.UUID) -> Optional[Employee]:
        stmt = (
            select(Employee)
            .options(
                selectinload(Employee.department),
                selectinload(Employee.attendance_records),
                selectinload(Employee.performance_records),
            )
            .where(Employee.user_id == user_id)
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def get_by_code(self, employee_code: str) -> Optional[Employee]:
        return self.db.execute(
            select(Employee).where(Employee.employee_code == employee_code.strip().upper())
        ).scalar_one_or_none()

    def list_employees(
        self,
        department_id: Optional[uuid.UUID] = None,
        search: Optional[str] = None,
    ) -> list[Employee]:
        stmt = select(Employee).options(
            selectinload(Employee.department),
            selectinload(Employee.attendance_records),
            selectinload(Employee.performance_records),
        )
        if department_id is not None:
            stmt = stmt.where(Employee.department_id == department_id)
        if search:
            pattern = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    Employee.employee_code.ilike(pattern),
                    Employee.full_name.ilike(pattern),
                    Employee.role_title.ilike(pattern),
                )
            )
        stmt = stmt.order_by(Employee.employee_code.asc())
        return list(self.db.execute(stmt).scalars().all())

    def get_attendance_for_date(self, employee_id: uuid.UUID, work_date) -> Optional[Attendance]:
        return self.db.execute(
            select(Attendance).where(
                Attendance.employee_id == employee_id,
                Attendance.work_date == work_date,
            )
        ).scalar_one_or_none()

    def get_performance_for_month(
        self, employee_id: uuid.UUID, period_month: str
    ) -> Optional[EmployeePerformance]:
        return self.db.execute(
            select(EmployeePerformance).where(
                EmployeePerformance.employee_id == employee_id,
                EmployeePerformance.period_month == period_month,
            )
        ).scalar_one_or_none()
