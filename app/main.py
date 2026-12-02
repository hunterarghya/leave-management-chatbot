from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel
from app.agent import run_leave_agent
from app.config import STATIC_DIR
from app.db import fetch_attendance, fetch_employees

app = FastAPI(title="Leave Management Agentic RAG")


class ChatRequest(BaseModel):
    employee_id: str
    message: str


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/employees")
def get_employees():
    return {"employees": fetch_employees()}


@app.get("/api/attendance")
def get_attendance(
    employee_id: str | None = Query(default=None),
    month: str | None = Query(default=None),
    status: str | None = Query(default=None),
):
    rows = fetch_attendance(
        employee_id=employee_id or None,
        month=month or None,
        status=status or None,
    )
    summary: dict[str, int] = {}
    for row in rows:
        s = row["status"]
        summary[s] = summary.get(s, 0) + 1
    return {"rows": rows, "summary": summary}


@app.post("/api/chat")
def chat(req: ChatRequest):
    msg = req.message.strip()
    if not msg:
        raise HTTPException(status_code=400, detail="Message cannot be empty.")
    try:
        return run_leave_agent(employee_id=req.employee_id, message=msg)
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc))

