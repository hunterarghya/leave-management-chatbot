import calendar
from datetime import date
from sqlalchemy import create_engine, text
from app.config import ADMIN_DB_URL


EMPLOYEES = [
    ("EMP001", "Alice Johnson", "Engineering", "alice@company.com"),
    ("EMP002", "Bob Smith", "Product", "bob@company.com"),
    ("EMP003", "Charlie Davis", "Design", "charlie@company.com"),
]


def _month_dates(year: int, month: int) -> list[date]:
    _, num_days = calendar.monthrange(year, month)
    return [date(year, month, day) for day in range(1, num_days + 1)]


def _first_friday_monday_pair(dates: list[date]) -> tuple[date | None, date | None]:
    """Find a Friday and following Monday within the same month for sandwich leave seeding."""
    for d in dates[:-3]:
        if d.weekday() == 4:  # Friday
            return d, dates[dates.index(d) + 3]
    return None, None


def _build_month_records(emp_id: str, year: int, month: int, is_current: bool) -> list[tuple]:
    dates = _month_dates(year, month)
    fri, mon = _first_friday_monday_pair(dates)
    weekdays = [d for d in dates if d.weekday() < 5]

    leave_dates: set[date] = set()
    half_dates: set[date] = set()
    holiday_dates: set[date] = set()

    if len(weekdays) > 10:
        holiday_dates.add(weekdays[10])  # Mid-month public holiday

    if is_current:
        if emp_id == "EMP001":
            # Alice: Friday + Monday sandwich leave -> 2 LEAVE + 2 sandwich WEEKLY_OFF = 4.0 effective leaves (2.0 left)
            if fri and mon:
                leave_dates.update([fri, mon])
        elif emp_id == "EMP002":
            # Bob: 6 full leaves + 1 half-day + sandwich -> triggers LOP
            if fri and mon:
                leave_dates.update([fri, mon])
            for d in weekdays:
                if d not in leave_dates and d not in holiday_dates and len(leave_dates) < 6:
                    leave_dates.add(d)
            for d in weekdays:
                if d not in leave_dates and d not in holiday_dates:
                    half_dates.add(d)
                    break
        elif emp_id == "EMP003":
            # Charlie: 1 full leave + 1 half-day = 1.5 effective leaves (4.5 left)
            for d in weekdays:
                if d not in holiday_dates:
                    leave_dates.add(d)
                    break
            for d in weekdays:
                if d not in leave_dates and d not in holiday_dates:
                    half_dates.add(d)
                    break
    else:
        # Previous month history
        if emp_id == "EMP001" and len(weekdays) > 2:
            leave_dates.add(weekdays[1])
        elif emp_id == "EMP002" and len(weekdays) > 5:
            leave_dates.update([weekdays[2], weekdays[3]])
        elif emp_id == "EMP003" and len(weekdays) > 4:
            half_dates.add(weekdays[4])

    rows = []
    for d in dates:
        if d in holiday_dates:
            status, notes = "HOLIDAY", "Company Holiday"
        elif d.weekday() >= 5:
            status, notes = "WEEKLY_OFF", "Weekend"
        elif d in leave_dates:
            status, notes = "LEAVE", "Planned Leave"
        elif d in half_dates:
            status, notes = "HALF_DAY", "Half-Day Leave"
        else:
            status, notes = "PRESENT", ""
        rows.append((emp_id, d, status, notes))
    return rows


def seed() -> None:
    engine = create_engine(ADMIN_DB_URL)
    with engine.begin() as conn:
        count = conn.execute(text("SELECT COUNT(*) FROM employees")).scalar_one()
        if count > 0:
            print("Database already seeded. Skipping.")
            return

        for emp_id, name, dept, email in EMPLOYEES:
            conn.execute(
                text(
                    "INSERT INTO employees (employee_id, name, department, email) "
                    "VALUES (:id, :name, :dept, :email)"
                ),
                {"id": emp_id, "name": name, "dept": dept, "email": email},
            )

        today = date.today()
        prev_year = today.year if today.month > 1 else today.year - 1
        prev_month = today.month - 1 if today.month > 1 else 12

        all_rows = []
        for emp_id, *_ in EMPLOYEES:
            all_rows.extend(_build_month_records(emp_id, prev_year, prev_month, is_current=False))
            all_rows.extend(_build_month_records(emp_id, today.year, today.month, is_current=True))

        conn.execute(
            text(
                "INSERT INTO attendance (employee_id, attendance_date, status, notes) "
                "VALUES (:emp_id, :att_date, :status, :notes)"
            ),
            [
                {"emp_id": r[0], "att_date": r[1], "status": r[2], "notes": r[3]}
                for r in all_rows
            ],
        )
        print(f"Seeded {len(EMPLOYEES)} employees and {len(all_rows)} attendance rows.")


if __name__ == "__main__":
    seed()

