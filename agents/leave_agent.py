from datetime import date
from langchain_core.messages import HumanMessage, ToolMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_google_genai import ChatGoogleGenerativeAI
from agents.guardrails import check_guardrails
from agents.rag import retrieve_policy
from agents.skills_loader import get_skill_catalog
from agents.tools import make_tools
from app.config import GEMINI_CHAT_MODEL, GOOGLE_API_KEY

_SYSTEM_TEMPLATE = """You are a helpful HR Leave & Attendance Assistant.
Today's date: {today}
Authenticated Employee: {emp_name} (employee_id={emp_id}, department={emp_dept})

STRICT RULES:
1. Only answer using the retrieved Company Leave Policy and database query results for {emp_id}.
2. Before querying the database, select a relevant skill below and call `load_skill(skill_name)` to inspect its schema, scripts, and calculation rules.
3. Never invent attendance numbers. Always query the database using your tools.
4. Keep your final response concise, accurate, and show the leave/LOP breakdown clearly.

--- RETRIEVED LEAVE POLICY ---
{policy_context}

--- AVAILABLE SKILLS (call `load_skill` to read full instructions) ---
{skill_catalog}
"""


def _extract_text(content) -> str:
    """Normalize LangChain AIMessage content (string or list of blocks) to plain text."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = [
            block["text"] if isinstance(block, dict) and "text" in block else str(block)
            for block in content
        ]
        return "\n".join(parts).strip()
    return str(content)


def run_leave_agent(employee_id: str, message: str, employees: list[dict]) -> dict:
    """Run guardrails -> policy RAG -> skill-guided LangChain tool-calling agent."""
    emp_map = {e["employee_id"]: e for e in employees}
    if employee_id not in emp_map:
        return {"answer": f"Unknown employee ID '{employee_id}'.", "blocked": True}

    allowed, refusal = check_guardrails(message, employee_id, employees)
    if not allowed:
        return {"answer": refusal, "blocked": True}

    policy_chunks = retrieve_policy(message, k=4)
    policy_context = "\n".join(f"[Chunk {i + 1}] {c}" for i, c in enumerate(policy_chunks))
    skill_catalog = get_skill_catalog()
    emp = emp_map[employee_id]

    sql_trace: list[dict] = []
    tools = make_tools(employee_id, employees, sql_trace)
    tool_map = {t.name: t for t in tools}

    llm = ChatGoogleGenerativeAI(
        model=GEMINI_CHAT_MODEL,
        google_api_key=GOOGLE_API_KEY,
        temperature=0,
    )
    prompt = ChatPromptTemplate.from_messages([
        ("system", _SYSTEM_TEMPLATE),
        MessagesPlaceholder("messages"),
    ])
    agent_chain = prompt | llm.bind_tools(tools)

    messages = [HumanMessage(content=message)]
    prompt_inputs = {
        "today": date.today().isoformat(),
        "emp_name": emp["name"],
        "emp_id": emp["employee_id"],
        "emp_dept": emp["department"],
        "policy_context": policy_context,
        "skill_catalog": skill_catalog,
    }

    for _ in range(8):
        response = agent_chain.invoke({**prompt_inputs, "messages": messages})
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
            output = f"Unknown tool: {tc['name']}" if tool_fn is None else tool_fn.invoke(tc["args"])
            messages.append(ToolMessage(content=str(output), tool_call_id=tc["id"]))

    return {
        "answer": "I could not finish calculating your request within the step limit. Please try rephrasing.",
        "blocked": False,
        "policy_chunks": policy_chunks,
        "sql_trace": sql_trace,
    }
