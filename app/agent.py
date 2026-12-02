from datetime import date
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from app.config import GEMINI_CHAT_MODEL, GOOGLE_API_KEY, SKILLS_PATH
from app.db import fetch_employees
from app.guardrails import check_guardrails
from app.rag import retrieve_policy
from app.tools import make_tools


def _extract_text(content) -> str:
    """Normalize LangChain AIMessage content (string or list of text blocks) to plain text."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = [
            block["text"] if isinstance(block, dict) and "text" in block else str(block)
            for block in content
        ]
        return "\n".join(parts).strip()
    return str(content)


def run_leave_agent(employee_id: str, message: str) -> dict:
    """Run guardrails -> policy RAG -> skill-guided LangChain tool-calling agent."""
    employees = fetch_employees()
    emp_map = {e["employee_id"]: e for e in employees}
    if employee_id not in emp_map:
        return {
            "answer": f"Unknown employee ID '{employee_id}'.",
            "blocked": True,
            "policy_chunks": [],
            "sql_trace": [],
        }

    allowed, refusal = check_guardrails(message, employee_id, employees)
    if not allowed:
        return {
            "answer": refusal,
            "blocked": True,
            "policy_chunks": [],
            "sql_trace": [],
        }

    policy_chunks = retrieve_policy(message, k=4)
    skills_doc = SKILLS_PATH.read_text(encoding="utf-8")
    emp = emp_map[employee_id]

    system_prompt = f"""You are a helpful HR Leave & Attendance Assistant.
Today's date: {date.today().isoformat()}
Authenticated Employee: {emp['name']} (employee_id={emp['employee_id']}, department={emp['department']})

STRICT RULES:
1. Only answer using the retrieved Company Leave Policy and database query results for {emp['employee_id']}.
2. Never invent attendance numbers. Always query the database first using your tools.
3. You may call multiple tools (e.g., monthly_summary.sql and sandwich_check.sql, or run_sql_query) before answering.
4. Keep your final response concise, accurate, and show the leave/LOP breakdown clearly.

--- RETRIEVED LEAVE POLICY ---
{chr(10).join(f"[Chunk {i+1}] {c}" for i, c in enumerate(policy_chunks))}

--- AGENT SKILLS & SCHEMA ---
{skills_doc}
"""

    sql_trace: list[dict] = []
    tools = make_tools(employee_id, sql_trace)
    tool_map = {t.name: t for t in tools}

    llm = ChatGoogleGenerativeAI(
        model=GEMINI_CHAT_MODEL,
        google_api_key=GOOGLE_API_KEY,
        temperature=0,
    ).bind_tools(tools)

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=message),
    ]

    for _ in range(6):
        response = llm.invoke(messages)
        messages.append(response)

        if not response.tool_calls:
            return {
                "answer": _extract_text(response.content),
                "blocked": False,
                "policy_chunks": policy_chunks,
                "sql_trace": sql_trace,
            }

        for tc in response.tool_calls:
            tool_fn = tool_map.get(tc["name"])
            if tool_fn is None:
                output = f"Unknown tool: {tc['name']}"
            else:
                output = tool_fn.invoke(tc["args"])
            messages.append(ToolMessage(content=str(output), tool_call_id=tc["id"]))

    return {
        "answer": "I could not finish calculating your request within the step limit. Please try rephrasing.",
        "blocked": False,
        "policy_chunks": policy_chunks,
        "sql_trace": sql_trace,
    }

