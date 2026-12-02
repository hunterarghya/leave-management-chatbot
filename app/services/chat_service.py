from agents.leave_agent import run_leave_agent
from app.repositories.attendance_repo import fetch_employees
from app.schemas import ChatResponse


def process_chat(employee_id: str, message: str) -> ChatResponse:
    employees = fetch_employees()
    result = run_leave_agent(employee_id=employee_id, message=message, employees=employees)
    return ChatResponse(**result)

