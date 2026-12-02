import re
from datetime import date, datetime
import psycopg
from psycopg.rows import dict_row
from app.config import ADMIN_DB_DSN, CHATBOT_DB_DSN

_FORBIDDEN_SQL = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|GRANT|REVOKE|CREATE|SET|COPY|EXECUTE|CALL)\b",
    re.IGNORECASE,
)


def validate_select_sql(sql: str) -> str:
    """Ensure SQL is a single read-only SELECT or WITH statement."""
    cleaned = sql.strip().rstrip(";").strip()
    if not cleaned:
        raise ValueError("SQL query cannot be empty.")
    if ";" in cleaned:
        raise ValueError("Multiple SQL statements are not allowed.")
    upper = cleaned.upper()
    if not (upper.startswith("SELECT") or upper.startswith("WITH")):
        raise ValueError("Only SELECT queries are allowed.")
    if _FORBIDDEN_SQL.search(cleaned):
        raise ValueError("Forbidden SQL keyword detected. Only read-only SELECT is permitted.")
    return cleaned


def _serialize_row(row: dict) -> dict:
    return {
        k: v.isoformat() if isinstance(v, (date, datetime)) else v
        for k, v in row.items()
    }


def execute_readonly_query(employee_id: str, sql: str, params: dict | None = None) -> list[dict]:
    """Run a SELECT query as `chatbot_reader` with RLS scoped to `employee_id`."""
    if not re.fullmatch(r"[A-Za-z0-9_-]+", employee_id):
        raise ValueError("Invalid employee_id format.")

    clean_sql = validate_select_sql(sql)

    with psycopg.connect(CHATBOT_DB_DSN, row_factory=dict_row) as conn:
        with conn.transaction():
            conn.execute("SET TRANSACTION READ ONLY")
            conn.execute(
                "SELECT set_config('app.current_employee_id', %s, true)",
                (employee_id,),
            )
            cur = conn.execute(clean_sql, params) if params is not None else conn.execute(clean_sql)
            return [_serialize_row(r) for r in cur.fetchall()]


def fetch_employees() -> list[dict]:
    """Fetch all employees for the UI user-switcher and authorization checks."""
    with psycopg.connect(ADMIN_DB_DSN, row_factory=dict_row) as conn:
        rows = conn.execute(
            "SELECT employee_id, name, department, email FROM employees ORDER BY employee_id"
        ).fetchall()
        return list(rows)


def fetch_attendance(
    employee_id: str | None = None,
    month: str | None = None,
    status: str | None = None,
) -> list[dict]:
    """Fetch attendance rows with optional filters for the developer table view."""
    clauses = ["1=1"]
    params: dict = {}

    if employee_id:
        clauses.append("a.employee_id = %(employee_id)s")
        params["employee_id"] = employee_id
    if month:
        clauses.append("TO_CHAR(a.attendance_date, 'YYYY-MM') = %(month)s")
        params["month"] = month
    if status:
        clauses.append("a.status = %(status)s")
        params["status"] = status

    sql = f"""
        SELECT a.employee_id, e.name, a.attendance_date, a.status, a.notes
        FROM attendance a
        JOIN employees e ON e.employee_id = a.employee_id
        WHERE {' AND '.join(clauses)}
        ORDER BY a.attendance_date DESC, a.employee_id ASC
    """
    with psycopg.connect(ADMIN_DB_DSN, row_factory=dict_row) as conn:
        rows = conn.execute(sql, params).fetchall()
        return [_serialize_row(r) for r in rows]

