from fastapi import FastAPI
from fastapi.responses import FileResponse
from app.config import STATIC_DIR
from app.routers import attendance, chat

app = FastAPI(title="Leave Management Agentic RAG")

app.include_router(attendance.router)
app.include_router(chat.router)


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")
