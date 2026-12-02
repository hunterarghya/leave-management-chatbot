import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
GEMINI_CHAT_MODEL = os.getenv("GEMINI_CHAT_MODEL", "gemini-2.5-flash")
GEMINI_EMBEDDING_MODEL = os.getenv("GEMINI_EMBEDDING_MODEL", "models/gemini-embedding-001")

_RAW_ADMIN_URL = os.getenv(
    "ADMIN_DB_URL",
    "postgresql://postgres:postgres@db:5432/leave_db",
)
_RAW_CHATBOT_URL = os.getenv(
    "CHATBOT_DB_URL",
    "postgresql://chatbot_reader:chatbot_readonly_pass@db:5432/leave_db",
)

# Standard libpq DSN for raw psycopg connections
ADMIN_DB_DSN = _RAW_ADMIN_URL.replace("postgresql+psycopg://", "postgresql://")
CHATBOT_DB_DSN = _RAW_CHATBOT_URL.replace("postgresql+psycopg://", "postgresql://")

# SQLAlchemy-style URL required internally by langchain-postgres PGVector
PGVECTOR_DB_URL = (
    ADMIN_DB_DSN.replace("postgresql://", "postgresql+psycopg://", 1)
    if ADMIN_DB_DSN.startswith("postgresql://")
    else ADMIN_DB_DSN
)

POLICY_PATH = BASE_DIR / "data" / "leave_policy.md"
SKILLS_PATH = BASE_DIR / "agents" / "skills" / "skills.md"
SCRIPTS_DIR = BASE_DIR / "agents" / "skills" / "scripts"
STATIC_DIR = BASE_DIR / "static"
