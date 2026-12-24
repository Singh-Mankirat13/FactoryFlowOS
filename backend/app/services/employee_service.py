from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional
import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.department import Attendance, AttendanceStatus, Department, Employee, EmployeePerformance
from app.models.user import User, UserRole
from app.repositories.employee_repository import EmployeeRepository
from app.schemas.employee import (
    AttendanceResponse,
    AttendanceUpsert,
    DepartmentCreate,
    DepartmentResponse,
    EmployeeCreate,
    EmployeeSummaryResponse,
    EmployeeUpdate,
    PerformanceResponse,
    PerformanceUpsert,
    WorkforceReportRow,
)


def compute_output_score(
    tasks_assigned: int,
    tasks_completed: int,
    defect_free_yield: Decimal,
    on_time_rate: Decimal,
) -> tuple[Decimal, Decimal]:
    """Compute balanced performance score without equating raw working hours with productivity."""
    completion_rate = (
        (Decimal(tasks_completed) / Decimal(tasks_assigned) * Decimal("100"))
        if tasks_assigned > 0
        else Decimal("100.00")
    ).quantize(Decimal("0.01"))
    score = (
        completion_rate * Decimal("0.40")
        + defect_free_yield * Decimal("0.35")
        + on_time_rate * Decimal("0.25")
    ).quantize(Decimal("0.01"))
    return completion_rate, score


def _to_performance_response(perf: EmployeePerformance) -> PerformanceResponse:
    comp_rate = (
        (Decimal(perf.tasks_completed) / Decimal(perf.tasks_assigned) * Decimal("100"))
        if perf.tasks_assigned > 0
        else Decimal("100.00")
    ).quantize(Decimal("0.01"))
    return PerformanceResponse(
        id=perf.id,
        employee_id=perf.employee_id,
        period_month=perf.period_month,
        tasks_assigned=perf.tasks_assigned,
        tasks_completed=perf.tasks_completed,
        task_completion_rate=comp_rate,
        defect_free_yield=perf.defect_free_yield,
        on_time_rate=perf.on_time_rate,
        hours_logged=perf.hours_logged,
        output_score=perf.output_score,
        reviewer_notes=perf.reviewer_notes,
    )


def _to_employee_summary(emp: Employee) -> EmployeeSummaryResponse:
    att_sorted = sorted(emp.attendance_records, key=lambda a: a.work_date, reverse=True)
    perf_sorted = sorted(emp.performance_records, key=lambda p: p.period_month)
    perf_responses = [_to_performance_response(p) for p in perf_sorted]
    latest_perf = perf_responses[-1] if perf_responses else None
    total_hours = (
        latest_perf.hours_logged
        if latest_perf is not None
        else sum((a.hours_worked for a in att_sorted), Decimal("0.00"))
    )

    return EmployeeSummaryResponse(
        id=emp.id,
        employee_code=emp.employee_code,
        user_id=emp.user_id,
        department_id=emp.department_id,
        department_name=emp.department.name if emp.department else "",
        full_name=emp.full_name,
        role_title=emp.role_title,
        hourly_rate=emp.hourly_rate,
        hire_date=emp.hire_date,
        is_active=emp.is_active,
        latest_attendance=att_sorted[0].status if att_sorted else None,
        total_hours_logged=Decimal(total_hours).quantize(Decimal("0.01")),
        latest_performance=latest_perf,
        performance_history=perf_responses,
        attendance_history=[AttendanceResponse.model_validate(a) for a in att_sorted[:30]],
    )


class EmployeeService:
    """Business logic for workshop employees, departments, attendance, and output evaluations."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = EmployeeRepository(db)

    def list_departments(self) -> list[DepartmentResponse]:
        rows = self.repo.list_departments_with_counts()
        return [
            DepartmentResponse(
                id=dept.id,
                code=dept.code,
                name=dept.name,
                description=dept.description,
                employee_count=int(cnt),
            )
            for dept, cnt in rows
        ]

    def create_department(self, payload: DepartmentCreate) -> DepartmentResponse:
        if self.repo.get_department_by_code(payload.code) is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Department code already exists.")
        dept = Department(
            code=payload.code,
            name=payload.name.strip(),
            description=payload.description,
        )
        self.db.add(dept)
        self.db.commit()
        self.db.refresh(dept)
        return DepartmentResponse(
            id=dept.id,
            code=dept.code,
            name=dept.name,
            description=dept.description,
            employee_count=0,
        )

    def list_employees(
        self,
        department_id: Optional[uuid.UUID] = None,
        search: Optional[str] = None,
    ) -> list[EmployeeSummaryResponse]:
        return [_to_employee_summary(e) for e in self.repo.list_employees(department_id=department_id, search=search)]

    def get_employee(self, employee_id: uuid.UUID) -> EmployeeSummaryResponse:
        emp = self.repo.get_by_id(employee_id)
        if emp is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found.")
        return _to_employee_summary(emp)

    def get_my_employee_profile(self, user: User) -> EmployeeSummaryResponse:
        emp = self.repo.get_by_user_id(user.id)
        if emp is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No employee profile is linked to this authenticated account.",
            )
        return _to_employee_summary(emp)

    def create_employee(self, payload: EmployeeCreate) -> EmployeeSummaryResponse:
        if self.repo.get_by_code(payload.employee_code) is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Employee code already exists.")
        if self.repo.get_department(payload.department_id) is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found.")
        if payload.user_id is not None:
            if self.db.get(User, payload.user_id) is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Linked user not found.")
            if self.repo.get_by_user_id(payload.user_id) is not None:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User is already linked to another employee.")

        emp = Employee(
            employee_code=payload.employee_code,
            department_id=payload.department_id,
            user_id=payload.user_id,
            full_name=payload.full_name.strip(),
            role_title=payload.role_title.strip(),
            hourly_rate=payload.hourly_rate.quantize(Decimal("0.01")),
            hire_date=payload.hire_date,
        )
        self.db.add(emp)
        self.db.commit()
        refreshed = self.repo.get_by_id(emp.id)
        assert refreshed is not None
        return _to_employee_summary(refreshed)

    def update_employee(self, employee_id: uuid.UUID, payload: EmployeeUpdate) -> EmployeeSummaryResponse:
        emp = self.repo.get_by_id(employee_id)
        if emp is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found.")

        if payload.department_id is not None and self.repo.get_department(payload.department_id) is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found.")

        if payload.user_id is not None and payload.user_id != emp.user_id:
            if self.db.get(User, payload.user_id) is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Linked user not found.")
            existing_link = self.repo.get_by_user_id(payload.user_id)
            if existing_link is not None and existing_link.id != emp.id:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User already linked to another employee.")
            emp.user_id = payload.user_id

        for field in ("department_id", "full_name", "role_title", "hourly_rate", "is_active"):
            val = getattr(payload, field)
            if val is not None:
                setattr(emp, field, val.strip() if isinstance(val, str) else val)

        self.db.commit()
        refreshed = self.repo.get_by_id(emp.id)
        assert refreshed is not None
        return _to_employee_summary(refreshed)

    def delete_employee(self, employee_id: uuid.UUID) -> None:
        emp = self.repo.get_by_id(employee_id)
        if emp is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found.")
        self.db.delete(emp)
        self.db.commit()

    def record_attendance(
        self, employee_id: uuid.UUID, payload: AttendanceUpsert, actor: User
    ) -> AttendanceResponse:
        emp = self.repo.get_by_id(employee_id)
        if emp is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found.")

        # Employees may only clock their own linked attendance; Managers+ can record any employee
        if actor.role == UserRole.EMPLOYEE and emp.user_id != actor.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Employees can only record attendance for their own profile.",
            )

        existing = self.repo.get_attendance_for_date(employee_id, payload.work_date)
        now = datetime.now(timezone.utc)
        if existing is not None:
            existing.status = payload.status
            existing.hours_worked = payload.hours_worked.quantize(Decimal("0.01"))
            existing.notes = payload.notes
            rec = existing
        else:
            rec = Attendance(
                employee_id=employee_id,
                work_date=payload.work_date,
                status=payload.status,
                check_in_at=now if payload.status in (AttendanceStatus.PRESENT, AttendanceStatus.LATE) else None,
                hours_worked=payload.hours_worked.quantize(Decimal("0.01")),
                notes=payload.notes,
            )
            self.db.add(rec)

        self.db.commit()
        self.db.refresh(rec)
        return AttendanceResponse.model_validate(rec)

    def record_performance(
        self, employee_id: uuid.UUID, payload: PerformanceUpsert
    ) -> PerformanceResponse:
        emp = self.repo.get_by_id(employee_id)
        if emp is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found.")

        _, output_score = compute_output_score(
            tasks_assigned=payload.tasks_assigned,
            tasks_completed=payload.tasks_completed,
            defect_free_yield=payload.defect_free_yield,
            on_time_rate=payload.on_time_rate,
        )

        existing = self.repo.get_performance_for_month(employee_id, payload.period_month)
        if existing is not None:
            existing.tasks_assigned = payload.tasks_assigned
            existing.tasks_completed = payload.tasks_completed
            existing.defect_free_yield = payload.defect_free_yield.quantize(Decimal("0.01"))
            existing.on_time_rate = payload.on_time_rate.quantize(Decimal("0.01"))
            existing.hours_logged = payload.hours_logged.quantize(Decimal("0.01"))
            existing.output_score = output_score
            existing.reviewer_notes = payload.reviewer_notes
            rec = existing
        else:
            rec = EmployeePerformance(
                employee_id=employee_id,
                period_month=payload.period_month,
                tasks_assigned=payload.tasks_assigned,
                tasks_completed=payload.tasks_completed,
                defect_free_yield=payload.defect_free_yield.quantize(Decimal("0.01")),
                on_time_rate=payload.on_time_rate.quantize(Decimal("0.01")),
                hours_logged=payload.hours_logged.quantize(Decimal("0.01")),
                output_score=output_score,
                reviewer_notes=payload.reviewer_notes,
            )
            self.db.add(rec)

        self.db.commit()
        self.db.refresh(rec)
        return _to_performance_response(rec)

    def get_workforce_report(self) -> list[WorkforceReportRow]:
        employees = self.repo.list_employees()
        rows: list[WorkforceReportRow] = []
        for emp in employees:
            total_hrs = sum((a.hours_worked for a in emp.attendance_records), Decimal("0.00"))
            present_days = sum(1 for a in emp.attendance_records if a.status == AttendanceStatus.PRESENT)
            late_days = sum(1 for a in emp.attendance_records if a.status == AttendanceStatus.LATE)
            leave_days = sum(1 for a in emp.attendance_records if a.status == AttendanceStatus.LEAVE)

            perf_sorted = sorted(emp.performance_records, key=lambda p: p.period_month)
            latest = perf_sorted[-1] if perf_sorted else None
            if latest is not None:
                comp_rate = (
                    (Decimal(latest.tasks_completed) / Decimal(latest.tasks_assigned) * Decimal("100"))
                    if latest.tasks_assigned > 0
                    else Decimal("100.00")
                ).quantize(Decimal("0.01"))
                out_score = latest.output_score
                yield_pct = latest.defect_free_yield
            else:
                comp_rate = Decimal("0.00")
                out_score = Decimal("0.00")
                yield_pct = Decimal("0.00")

            rows.append(
                WorkforceReportRow(
                    employee_id=emp.id,
                    employee_code=emp.employee_code,
                    full_name=emp.full_name,
                    department_name=emp.department.name if emp.department else "",
                    total_hours_worked=Decimal(total_hrs).quantize(Decimal("0.01")),
                    present_days=present_days,
                    late_days=late_days,
                    leave_days=leave_days,
                    latest_output_score=out_score,
                    latest_task_completion_rate=comp_rate,
                    latest_defect_free_yield=yield_pct,
                )
            )
        return rows
