import calendar
import json
import re
from datetime import date
from langchain_core.tools import tool
from agents.guardrails import find_other_employee_reference
from agents.skills_loader import read_skill_instructions
from app.config import SCRIPTS_DIR
from app.repositories.attendance_repo import execute_readonly_query


def _default_month_range() -> tuple[date, date]:
    today = date.today()
    _, last_day = calendar.monthrange(today.year, today.month)
    return date(today.year, today.month, 1), date(today.year, today.month, last_day)


def _authorize_tool_access(
    employee_id: str, employees: list[dict], sql: str = ""
) -> str | None:
    """Verify active user and deny any query referencing another employee's data."""
    valid_ids = {e["employee_id"] for e in employees}
    if employee_id not in valid_ids:
        return f"Access denied: unknown employee '{employee_id}'."

    if sql:
        other_emp = find_other_employee_reference(sql, employee_id, employees)
        if other_emp:
            return (
                f"Access denied: tool blocked query referencing '{other_emp}'. "
                f"You may only query data for '{employee_id}'."
            )
    return None


def make_tools(employee_id: str, employees: list[dict], sql_trace: list[dict]) -> list:
    """Create skill-loading and authorized read-only SQL tools scoped to `employee_id`."""

    @tool
    def load_skill(skill_name: str) -> str:
        """Load the full schema, query instructions, and runbook for a listed skill."""
        instructions = read_skill_instructions(skill_name)
        sql_trace.append({"tool": "load_skill", "skill": skill_name})
        return instructions

    @tool
    def run_prebuilt_query(script_name: str, month_start: str = "", month_end: str = "") -> str:
        """Run a prebuilt SQL script from agents/skills/scripts/ (e.g. 'monthly_summary.sql'
        or 'sandwich_check.sql'). Dates must be YYYY-MM-DD; omit them for the current month.
        """
        auth_err = _authorize_tool_access(employee_id, employees)
        if auth_err:
            return auth_err

        if not re.fullmatch(r"[a-zA-Z0-9_]+\.sql", script_name):
            return "Error: Invalid script name. Use e.g. 'monthly_summary.sql'."

        script_path = SCRIPTS_DIR / script_name
        if not script_path.exists():
            available = [p.name for p in SCRIPTS_DIR.glob("*.sql")]
            return f"Error: Script '{script_name}' not found. Available: {available}"

        default_start, default_end = _default_month_range()
        try:
            start_dt = date.fromisoformat(month_start) if month_start else default_start
            end_dt = date.fromisoformat(month_end) if month_end else default_end
            sql = script_path.read_text(encoding="utf-8")
            rows = execute_readonly_query(
                employee_id,
                sql,
                {"month_start": start_dt, "month_end": end_dt},
            )
            sql_trace.append({
                "tool": "run_prebuilt_query",
                "script": script_name,
                "params": {"month_start": start_dt.isoformat(), "month_end": end_dt.isoformat()},
                "row_count": len(rows),
                "rows": rows,
            })
            return json.dumps(rows)
        except Exception as exc:
            return f"Query error: {exc}"

    @tool
    def run_sql_query(sql: str) -> str:
        """Execute a read-only PostgreSQL SELECT query against `employees` and `attendance`
        for the authenticated employee only.
        """
        auth_err = _authorize_tool_access(employee_id, employees, sql=sql)
        if auth_err:
            return auth_err

        try:
            rows = execute_readonly_query(employee_id, sql)
            sql_trace.append({
                "tool": "run_sql_query",
                "sql": sql,
                "row_count": len(rows),
                "rows": rows[:20],
            })
            return json.dumps(rows)
        except Exception as exc:
            return f"Query error: {exc}"

    return [load_skill, run_prebuilt_query, run_sql_query]
