import re
from datetime import date, datetime
from sqlalchemy import create_engine, text
from app.config import ADMIN_DB_URL, CHATBOT_DB_URL

admin_engine = create_engine(ADMIN_DB_URL, pool_pre_ping=True)
chatbot_engine = create_engine(CHATBOT_DB_URL, pool_pre_ping=True)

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
    out = {}
    for k, v in row.items():
        if isinstance(v, (date, datetime)):
            out[k] = v.isoformat()
        else:
            out[k] = v
    return out


def execute_readonly_query(employee_id: str, sql: str, params: dict | None = None) -> list[dict]:
    """Run a SELECT query as `chatbot_reader` with RLS scoped to `employee_id`."""
    if not re.fullmatch(r"[A-Za-z0-9_-]+", employee_id):
        raise ValueError("Invalid employee_id format.")

    clean_sql = validate_select_sql(sql)

    with chatbot_engine.connect() as conn:
        with conn.begin():
            conn.execute(text("SET TRANSACTION READ ONLY"))
            conn.execute(
                text("SELECT set_config('app.current_employee_id', :emp_id, true)"),
                {"emp_id": employee_id},
            )
            result = conn.execute(text(clean_sql), params or {})
            return [_serialize_row(dict(r)) for r in result.mappings().all()]


def fetch_employees() -> list[dict]:
    """Fetch all employees for the UI user-switcher and developer table."""
    with admin_engine.connect() as conn:
        rows = conn.execute(
            text("SELECT employee_id, name, department, email FROM employees ORDER BY employee_id")
        ).mappings().all()
        return [dict(r) for r in rows]


def fetch_attendance(
    employee_id: str | None = None,
    month: str | None = None,
    status: str | None = None,
) -> list[dict]:
    """Fetch attendance rows with optional filters for the developer table view."""
    clauses = ["1=1"]
    params: dict = {}

    if employee_id:
        clauses.append("a.employee_id = :employee_id")
        params["employee_id"] = employee_id
    if month:
        clauses.append("TO_CHAR(a.attendance_date, 'YYYY-MM') = :month")
        params["month"] = month
    if status:
        clauses.append("a.status = :status")
        params["status"] = status

    sql = f"""
        SELECT a.employee_id, e.name, a.attendance_date, a.status, a.notes
        FROM attendance a
        JOIN employees e ON e.employee_id = a.employee_id
        WHERE {' AND '.join(clauses)}
        ORDER BY a.attendance_date DESC, a.employee_id ASC
    """
    with admin_engine.connect() as conn:
        rows = conn.execute(text(sql), params).mappings().all()
        return [_serialize_row(dict(r)) for r in rows]

