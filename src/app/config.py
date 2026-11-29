"""Settings read from environment variables (see .env.example)."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

DATA_DIR = ROOT / "data"
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3.5:9b")
LLM_TIMEOUT_S = float(os.getenv("LLM_TIMEOUT_S", "60"))
TOOL_TIMEOUT_S = float(os.getenv("TOOL_TIMEOUT_S", "3"))
DB_PATH = Path(os.getenv("DB_PATH", str(ROOT / "agent.db")))
MAX_INPUT_CHARS = int(os.getenv("MAX_INPUT_CHARS", "500"))
MAX_STEPS = int(os.getenv("MAX_STEPS", "3"))
RECENT_TURNS = int(os.getenv("RECENT_TURNS", "6"))
