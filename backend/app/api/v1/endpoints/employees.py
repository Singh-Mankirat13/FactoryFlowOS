from typing import Optional
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_roles
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.auth import MessageResponse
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
from app.services.employee_service import EmployeeService

router = APIRouter(prefix="/employees", tags=["Employees & Performance"])


@router.get("/departments", response_model=list[DepartmentResponse], summary="List workshop departments")
def list_departments(
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DepartmentResponse]:
    return EmployeeService(db).list_departments()


@router.post(
    "/departments",
    response_model=DepartmentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create department (Owner / Administrator)",
)
def create_department(
    payload: DepartmentCreate,
    _: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMINISTRATOR)),
    db: Session = Depends(get_db),
) -> DepartmentResponse:
    return EmployeeService(db).create_department(payload)


@router.get("/me", response_model=EmployeeSummaryResponse, summary="Get linked employee profile for current user")
def get_my_employee_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EmployeeSummaryResponse:
    return EmployeeService(db).get_my_employee_profile(current_user)


@router.get(
    "/reports/summary",
    response_model=list[WorkforceReportRow],
    summary="Workforce working-hours and balanced performance report",
)
def get_workforce_report(
    _: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMINISTRATOR, UserRole.MANAGER)),
    db: Session = Depends(get_db),
) -> list[WorkforceReportRow]:
    return EmployeeService(db).get_workforce_report()


@router.get("", response_model=list[EmployeeSummaryResponse], summary="List employees with department and metrics")
def list_employees(
    department_id: Optional[uuid.UUID] = Query(default=None),
    search: Optional[str] = Query(default=None),
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[EmployeeSummaryResponse]:
    return EmployeeService(db).list_employees(department_id=department_id, search=search)


@router.get("/{employee_id}", response_model=EmployeeSummaryResponse, summary="Get employee profile and histories")
def get_employee(
    employee_id: uuid.UUID,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EmployeeSummaryResponse:
    return EmployeeService(db).get_employee(employee_id)


@router.post(
    "",
    response_model=EmployeeSummaryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create employee profile (Manager+)",
)
def create_employee(
    payload: EmployeeCreate,
    _: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMINISTRATOR, UserRole.MANAGER)),
    db: Session = Depends(get_db),
) -> EmployeeSummaryResponse:
    return EmployeeService(db).create_employee(payload)


@router.patch(
    "/{employee_id}",
    response_model=EmployeeSummaryResponse,
    summary="Update employee profile or department (Manager+)",
)
def update_employee(
    employee_id: uuid.UUID,
    payload: EmployeeUpdate,
    _: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMINISTRATOR, UserRole.MANAGER)),
    db: Session = Depends(get_db),
) -> EmployeeSummaryResponse:
    return EmployeeService(db).update_employee(employee_id, payload)


@router.delete(
    "/{employee_id}",
    response_model=MessageResponse,
    summary="Delete employee profile (Owner / Administrator)",
)
def delete_employee(
    employee_id: uuid.UUID,
    _: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMINISTRATOR)),
    db: Session = Depends(get_db),
) -> MessageResponse:
    EmployeeService(db).delete_employee(employee_id)
    return MessageResponse(message="Employee deleted.")


@router.post(
    "/{employee_id}/attendance",
    response_model=AttendanceResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Log or update daily attendance (Manager+ for any staff; Employee for self only)",
)
def record_attendance(
    employee_id: uuid.UUID,
    payload: AttendanceUpsert,
    actor: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AttendanceResponse:
    return EmployeeService(db).record_attendance(employee_id, payload, actor=actor)


@router.get(
    "/{employee_id}/attendance",
    response_model=list[AttendanceResponse],
    summary="Get employee attendance history",
)
def get_employee_attendance(
    employee_id: uuid.UUID,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[AttendanceResponse]:
    return EmployeeService(db).get_employee(employee_id).attendance_history


@router.post(
    "/{employee_id}/performance",
    response_model=PerformanceResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Record monthly task & quality evaluation (Manager+)",
)
def record_performance(
    employee_id: uuid.UUID,
    payload: PerformanceUpsert,
    _: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMINISTRATOR, UserRole.MANAGER)),
    db: Session = Depends(get_db),
) -> PerformanceResponse:
    return EmployeeService(db).record_performance(employee_id, payload)


@router.get(
    "/{employee_id}/performance",
    response_model=list[PerformanceResponse],
    summary="Get employee monthly performance history",
)
def get_employee_performance(
    employee_id: uuid.UUID,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PerformanceResponse]:
    return EmployeeService(db).get_employee(employee_id).performance_history
