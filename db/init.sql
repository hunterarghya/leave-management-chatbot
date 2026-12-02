CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS employees (
    employee_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    department TEXT NOT NULL,
    email TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS attendance (
    id SERIAL PRIMARY KEY,
    employee_id TEXT NOT NULL REFERENCES employees(employee_id),
    attendance_date DATE NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('PRESENT', 'LEAVE', 'WEEKLY_OFF', 'HOLIDAY', 'HALF_DAY')),
    notes TEXT NOT NULL DEFAULT '',
    UNIQUE (employee_id, attendance_date)
);

CREATE INDEX IF NOT EXISTS idx_attendance_emp_date
    ON attendance (employee_id, attendance_date);

-- Dedicated least-privilege role for the LangChain agent
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'chatbot_reader') THEN
        CREATE ROLE chatbot_reader
            WITH LOGIN PASSWORD 'chatbot_readonly_pass'
            NOSUPERUSER NOCREATEDB NOCREATEROLE;
    END IF;
END
$$;

REVOKE ALL ON ALL TABLES IN SCHEMA public FROM chatbot_reader;
GRANT USAGE ON SCHEMA public TO chatbot_reader;
GRANT SELECT ON employees, attendance TO chatbot_reader;

-- Enforce user-level isolation at the database layer via Row-Level Security
ALTER TABLE employees ENABLE ROW LEVEL SECURITY;
ALTER TABLE attendance ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS employees_self_select ON employees;
CREATE POLICY employees_self_select ON employees
    FOR SELECT TO chatbot_reader
    USING (employee_id = current_setting('app.current_employee_id', true));

DROP POLICY IF EXISTS attendance_self_select ON attendance;
CREATE POLICY attendance_self_select ON attendance
    FOR SELECT TO chatbot_reader
    USING (employee_id = current_setting('app.current_employee_id', true));

