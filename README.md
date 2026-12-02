# Leave Management Agentic RAG Chatbot

> **Prototype Demonstration:** This project is a minimal, Dockerized prototype demonstrating an agentic RAG workflow using **LangChain (LCEL)**, **PostgreSQL + pgvector**, **Google Gemini**, and **Postgres Row-Level Security (RLS)** for employee leave and attendance queries.

---

## What It Demonstrates

1. **Policy RAG (`pgvector`)**: Embeds `data/leave_policy.md` into PostgreSQL using `pgvector` and retrieves the top-k relevant policy rules (monthly quota, sandwich leave rules, LOP calculation).
2. **Skill-Guided LangChain Agent (LCEL)**: Exposes skill metadata (`name`, `description`) from `agents/skills/skills.md` and progressively discloses the full schema/runbook via `load_skill`, alongside `run_prebuilt_query` and `run_sql_query` bound via `prompt | llm.bind_tools(tools)`.
3. **Guardrails & Defense-in-Depth Isolation**:
   - **Topic & Privacy Guardrail** (`agents/guardrails.py`): Blocks off-topic questions and cross-employee requests.
   - **Tool-Level Authorization** (`agents/tools.py`): Authorizes the active employee before any DB call and rejects queries referencing other employees.
   - **Database-Level Enforcement** (`db/init.sql` + `app/repositories/attendance_repo.py`): Queries execute inside a `READ ONLY` transaction using the `SELECT`-only `chatbot_reader` role with Postgres **Row-Level Security (RLS)** scoped to `app.current_employee_id`.
4. **Split-View Developer UI** (`static/index.html`): Chatbot + employee switcher + debug trace on the left, paired with a live filterable attendance verification table on the right.

---

## How It Works

### Request Lifecycle

```mermaid
flowchart TD
    U["Employee Prompt + Active Employee ID"] --> G["Guardrails (agents/guardrails.py)"]
    G -- "Off-topic or mentions another employee" --> R["Polite Refusal (Blocked)"]
    G -- "Allowed" --> RAG["Policy RAG (agents/rag.py -> pgvector)"]
    RAG -- "Top-k chunks from leave_policy.md" --> A["LangChain Agent (agents/leave_agent.py)"]
    SK["Skill Metadata (name + description)"] --> A
    A -- "1. load_skill (progressive disclosure)" --> SK_FULL["agents/skills/skills.md"]
    A -- "2. SQL tool call" --> T["Tool Auth Gate (agents/tools.py)"]
    T -- "Denied (other user)" --> A
    T -- "Authorized" --> DB["attendance_repo.py (psycopg SELECT-only + RLS)"]
    DB <--> PG["PostgreSQL (chatbot_reader role)"]
    A -- "Final Answer + SQL Trace" --> UI["Split-View HTML UI (static/index.html)"]
```

### Layered Architecture

```mermaid
flowchart LR
    UI["static/index.html"] --> R["app/routers/ (HTTP)"]
    R --> S["app/services/ (Orchestration)"]
    S --> AG["agents/ (Guardrails, RAG, Tools, LangChain Agent)"]
    S --> REPO["app/repositories/attendance_repo.py"]
    AG --> REPO
    REPO --> PG["PostgreSQL + pgvector"]
```

---

## Project Structure

```text
leave_management_agent/
├── docker-compose.yml                # PostgreSQL (pgvector) + FastAPI app
├── Dockerfile                        # Python 3.11 container image
├── requirements.txt                  # Minimal dependencies
├── .env.example                      # Environment variable template
├── app/
│   ├── main.py                       # FastAPI app & static UI route
│   ├── config.py                     # Settings, DSNs & file paths
│   ├── schemas.py                    # Pydantic request/response models
│   ├── routers/                      # HTTP routes (chat, attendance)
│   ├── services/                     # Business & orchestration layer
│   └── repositories/                 # Raw psycopg queries & RLS executor
├── agents/
│   ├── leave_agent.py                # LCEL prompt | llm.bind_tools(tools) loop
│   ├── guardrails.py                 # Cross-user check & LCEL topic classifier
│   ├── rag.py                        # Policy chunking, embedding & pgvector lookup
│   ├── tools.py                      # User-authorized DB tools
│   ├── skills_loader.py              # Frontmatter parser & progressive skill loader
│   └── skills/
│       ├── skills.md                 # Frontmatter metadata + DB schema & runbook
│       └── scripts/                  # Prebuilt SQL queries (monthly_summary, sandwich_check)
├── data/
│   └── leave_policy.md               # Sample company leave policy
├── db/
│   ├── init.sql                      # Tables, pgvector, chatbot_reader role & RLS
│   └── seed.py                       # Seeds 3 sample employees & 2 months of attendance
└── static/
    └── index.html                    # Single-file split-view UI
```

---

## How to Run (Docker)

### 1. Configure Environment
Copy `.env.example` to `.env` and add your Gemini API key:

```bash
cp .env.example .env
```

Set `GOOGLE_API_KEY` in `.env`:
```env
GOOGLE_API_KEY=your-google-api-key-here
GEMINI_CHAT_MODEL=gemini-2.5-flash
GEMINI_EMBEDDING_MODEL=models/gemini-embedding-001
```

### 2. Start the Stack
```bash
docker compose up --build
```
Startup automatically initializes the database (`db/init.sql`), seeds sample employees and attendance records (`db/seed.py`), and starts FastAPI on port `8000`.

### 3. Open the Prototype UI
Visit **http://localhost:8000** in your browser.

- **Left Panel (Chatbot)**: Switch the active employee (`EMP001` Alice, `EMP002` Bob, `EMP003` Charlie), try the quick-test prompts, and inspect the expandable debug trace (retrieved policy chunks + executed SQL).
- **Right Panel (Attendance Table)**: Filter raw Postgres attendance rows by employee, month, and status to verify the chatbot's calculations.

### Seeded Test Scenarios (Current Month)
- **`EMP001` (Alice Johnson)**: 2 full leaves around a weekend (Friday + Monday) triggering **2 sandwich leave days** → `4.0` effective leaves (`2.0` left, `0` LOP).
- **`EMP002` (Bob Smith)**: 6 full leaves + 1 half-day + 2 sandwich days → exceeds the 6-day monthly quota and triggers **LOP**.
- **`EMP003` (Charlie Davis)**: 1 full leave + 1 half-day → `1.5` effective leaves (`4.5` left, `0` LOP).

### Stop Containers
```bash
docker compose down
```
*(Add `-v` if you want to reset the Postgres volume and re-seed from scratch.)*

