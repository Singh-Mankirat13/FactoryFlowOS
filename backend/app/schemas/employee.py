from datetime import date, datetime
from decimal import Decimal
from typing import Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.department import AttendanceStatus


class DepartmentCreate(BaseModel):
    code: str = Field(min_length=2, max_length=32)
    name: str = Field(min_length=2, max_length=120)
    description: Optional[str] = Field(default=None, max_length=500)

    @field_validator("code")
    @classmethod
    def normalize_code(cls, v: str) -> str:
        return v.strip().upper()


class DepartmentResponse(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    description: Optional[str]
    employee_count: int = 0


class EmployeeCreate(BaseModel):
    employee_code: str = Field(min_length=2, max_length=32)
    department_id: uuid.UUID
    user_id: Optional[uuid.UUID] = None
    full_name: str = Field(min_length=2, max_length=120)
    role_title: str = Field(min_length=2, max_length=120)
    hourly_rate: Decimal = Field(ge=Decimal("0.00"), default=Decimal("32.00"))
    hire_date: date

    @field_validator("employee_code")
    @classmethod
    def normalize_emp_code(cls, v: str) -> str:
        return v.strip().upper()


class EmployeeUpdate(BaseModel):
    department_id: Optional[uuid.UUID] = None
    user_id: Optional[uuid.UUID] = None
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    role_title: Optional[str] = Field(default=None, min_length=2, max_length=120)
    hourly_rate: Optional[Decimal] = Field(default=None, ge=Decimal("0.00"))
    is_active: Optional[bool] = None


class AttendanceUpsert(BaseModel):
    work_date: date
    status: AttendanceStatus
    hours_worked: Decimal = Field(ge=Decimal("0.00"), le=Decimal("24.00"), default=Decimal("8.00"))
    notes: Optional[str] = Field(default=None, max_length=255)


class AttendanceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    employee_id: uuid.UUID
    work_date: date
    status: AttendanceStatus
    check_in_at: Optional[datetime]
    check_out_at: Optional[datetime]
    hours_worked: Decimal
    notes: Optional[str]


class PerformanceUpsert(BaseModel):
    period_month: str = Field(pattern=r"^\d{4}-\d{2}$", description="YYYY-MM")
    tasks_assigned: int = Field(ge=0)
    tasks_completed: int = Field(ge=0)
    defect_free_yield: Decimal = Field(ge=Decimal("0.00"), le=Decimal("100.00"))
    on_time_rate: Decimal = Field(ge=Decimal("0.00"), le=Decimal("100.00"))
    hours_logged: Decimal = Field(ge=Decimal("0.00"))
    reviewer_notes: Optional[str] = Field(default=None, max_length=500)

    @field_validator("tasks_completed")
    @classmethod
    def check_completed_lte_assigned(cls, v: int, info) -> int:
        assigned = info.data.get("tasks_assigned")
        if assigned is not None and v > assigned:
            raise ValueError("tasks_completed cannot exceed tasks_assigned")
        return v


class PerformanceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    employee_id: uuid.UUID
    period_month: str
    tasks_assigned: int
    tasks_completed: int
    task_completion_rate: Decimal
    defect_free_yield: Decimal
    on_time_rate: Decimal
    hours_logged: Decimal
    output_score: Decimal
    reviewer_notes: Optional[str]


class EmployeeSummaryResponse(BaseModel):
    id: uuid.UUID
    employee_code: str
    user_id: Optional[uuid.UUID]
    department_id: uuid.UUID
    department_name: str
    full_name: str
    role_title: str
    hourly_rate: Decimal
    hire_date: date
    is_active: bool
    latest_attendance: Optional[AttendanceStatus] = None
    total_hours_logged: Decimal
    latest_performance: Optional[PerformanceResponse] = None
    performance_history: list[PerformanceResponse]
    attendance_history: list[AttendanceResponse]


class WorkforceReportRow(BaseModel):
    employee_id: uuid.UUID
    employee_code: str
    full_name: str
    department_name: str
    total_hours_worked: Decimal
    present_days: int
    late_days: int
    leave_days: int
    latest_output_score: Decimal
    latest_task_completion_rate: Decimal
    latest_defect_free_yield: Decimal
