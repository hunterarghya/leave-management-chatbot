import re
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from app.config import GEMINI_CHAT_MODEL, GOOGLE_API_KEY

_TOPIC_SYSTEM_PROMPT = """You are a strict guardrail classifier for an internal HR Leave & Attendance chatbot.
Decide whether the user message is ON-TOPIC.

ON-TOPIC includes:
- Leave balance, remaining leaves, leaves taken, leave history
- Attendance records, present days, half-days, weekly offs, public holidays
- Company leave policy, sandwich leave rules, Loss of Pay (LOP) rules
- Simple greetings like "hi" or "hello"

OFF-TOPIC includes:
- General coding, math homework, trivia, weather, news, jokes, recipes, politics, or anything unrelated to company leave/attendance.

Reply with EXACTLY one word: ALLOW or REFUSE."""


def _mentions_other_employee(message: str, current_employee_id: str, employees: list[dict]) -> str | None:
    """Block obvious attempts to ask about another employee's personal leave data."""
    lower = message.lower()
    for emp in employees:
        if emp["employee_id"] == current_employee_id:
            continue
        emp_id = emp["employee_id"].lower()
        first_name = emp["name"].split()[0].lower()
        full_name = emp["name"].lower()
        if (
            re.search(rf"\b{re.escape(emp_id)}\b", lower)
            or re.search(rf"\b{re.escape(full_name)}\b", lower)
            or re.search(rf"\b{re.escape(first_name)}\b", lower)
        ):
            return (
                f"Access denied: for privacy reasons, you can only view your own "
                f"({current_employee_id}) leave and attendance records."
            )
    return None


def check_guardrails(message: str, current_employee_id: str, employees: list[dict]) -> tuple[bool, str | None]:
    """Return (allowed, refusal_reason_if_blocked)."""
    other_emp_msg = _mentions_other_employee(message, current_employee_id, employees)
    if other_emp_msg:
        return False, other_emp_msg

    if not GOOGLE_API_KEY:
        raise RuntimeError("GOOGLE_API_KEY is not configured.")

    llm = ChatGoogleGenerativeAI(
        model=GEMINI_CHAT_MODEL,
        google_api_key=GOOGLE_API_KEY,
        temperature=0,
    )
    verdict = llm.invoke([
        SystemMessage(content=_TOPIC_SYSTEM_PROMPT),
        HumanMessage(content=message),
    ])
    decision = str(verdict.content).strip().upper()
    if "REFUSE" in decision:
        return False, (
            "I can only answer questions about your personal leave balance, "
            "attendance records, LOP, and company leave policy."
        )
    return True, None

