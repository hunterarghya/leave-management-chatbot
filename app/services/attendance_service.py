from app.repositories.attendance_repo import fetch_attendance, fetch_employees
from app.schemas import AttendanceResponse, EmployeesResponse


def list_employees() -> EmployeesResponse:
    return EmployeesResponse(employees=fetch_employees())


def list_attendance(
    employee_id: str | None = None,
    month: str | None = None,
    status: str | None = None,
) -> AttendanceResponse:
    rows = fetch_attendance(employee_id=employee_id, month=month, status=status)
    summary: dict[str, int] = {}
    for row in rows:
        key = row["status"]
        summary[key] = summary.get(key, 0) + 1
    return AttendanceResponse(rows=rows, summary=summary)

