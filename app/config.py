import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
GEMINI_CHAT_MODEL = os.getenv("GEMINI_CHAT_MODEL", "gemini-2.5-flash")
GEMINI_EMBEDDING_MODEL = os.getenv("GEMINI_EMBEDDING_MODEL", "models/gemini-embedding-001")

ADMIN_DB_URL = os.getenv(
    "ADMIN_DB_URL",
    "postgresql+psycopg://postgres:postgres@db:5432/leave_db",
)
CHATBOT_DB_URL = os.getenv(
    "CHATBOT_DB_URL",
    "postgresql+psycopg://chatbot_reader:chatbot_readonly_pass@db:5432/leave_db",
)

POLICY_PATH = BASE_DIR / "data" / "leave_policy.md"
SKILLS_PATH = BASE_DIR / "skills" / "skills.md"
SCRIPTS_DIR = BASE_DIR / "skills" / "scripts"
STATIC_DIR = BASE_DIR / "static"

