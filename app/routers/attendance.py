from fastapi import APIRouter, Query
from app.schemas import AttendanceResponse, EmployeesResponse, HealthResponse
from app.services.attendance_service import list_attendance, list_employees

router = APIRouter(prefix="/api", tags=["attendance"])


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(status="ok")


@router.get("/employees", response_model=EmployeesResponse)
def get_employees() -> EmployeesResponse:
    return list_employees()


@router.get("/attendance", response_model=AttendanceResponse)
def get_attendance(
    employee_id: str | None = Query(default=None),
    month: str | None = Query(default=None),
    status: str | None = Query(default=None),
) -> AttendanceResponse:
    return list_attendance(
        employee_id=employee_id or None,
        month=month or None,
        status=status or None,
    )

