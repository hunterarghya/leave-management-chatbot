import re
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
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


def find_other_employee_reference(
    text: str, current_employee_id: str, employees: list[dict]
) -> str | None:
    """Return the referenced employee_id if `text` mentions any employee other than `current_employee_id`."""
    lower = text.lower()
    for emp in employees:
        if emp["employee_id"] == current_employee_id:
            continue
        candidates = [
            emp["employee_id"].lower(),
            emp["name"].lower(),
            emp["name"].split()[0].lower(),
            emp["email"].lower(),
        ]
        if any(re.search(rf"\b{re.escape(term)}\b", lower) for term in candidates):
            return emp["employee_id"]
    return None


def check_guardrails(
    message: str, current_employee_id: str, employees: list[dict]
) -> tuple[bool, str | None]:
    """Block cross-employee requests and off-topic questions using an LCEL classifier chain."""
    other_emp = find_other_employee_reference(message, current_employee_id, employees)
    if other_emp:
        return False, (
            f"Access denied: for privacy reasons, you can only view your own "
            f"({current_employee_id}) leave and attendance records."
        )

    if not GOOGLE_API_KEY:
        raise RuntimeError("GOOGLE_API_KEY is not configured.")

    llm = ChatGoogleGenerativeAI(
        model=GEMINI_CHAT_MODEL,
        google_api_key=GOOGLE_API_KEY,
        temperature=0,
    )
    topic_chain = (
        ChatPromptTemplate.from_messages([
            ("system", _TOPIC_SYSTEM_PROMPT),
            ("human", "{message}"),
        ])
        | llm
        | StrOutputParser()
    )

    decision = topic_chain.invoke({"message": message}).strip().upper()
    if "REFUSE" in decision:
        return False, (
            "I can only answer questions about your personal leave balance, "
            "attendance records, LOP, and company leave policy."
        )
    return True, None

