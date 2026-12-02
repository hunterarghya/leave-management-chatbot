from typing import Any
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str


class EmployeeOut(BaseModel):
    employee_id: str
    name: str
    department: str
    email: str


class EmployeesResponse(BaseModel):
    employees: list[EmployeeOut]


class AttendanceRowOut(BaseModel):
    employee_id: str
    name: str
    attendance_date: str
    status: str
    notes: str


class AttendanceResponse(BaseModel):
    rows: list[AttendanceRowOut]
    summary: dict[str, int]


class ChatRequest(BaseModel):
    employee_id: str
    message: str


class ChatResponse(BaseModel):
    answer: str
    blocked: bool = False
    policy_chunks: list[str] = Field(default_factory=list)
    sql_trace: list[dict[str, Any]] = Field(default_factory=list)

