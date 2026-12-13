"""Settings, read from environment variables and an optional .env file."""
import json
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def _load_dotenv():
    env_file = BASE_DIR / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key and value and key not in os.environ:
            os.environ[key] = value


_load_dotenv()

# --- AI -------------------------------------------------------------------
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "").strip()
LIVE_AI = bool(ANTHROPIC_API_KEY)  # no key -> demo mode (simple rules, no tokens used)

# Small/cheap model for the frequent jobs, a stronger one for grading free-text answers.
MODEL_EXPLAIN = os.environ.get("MODEL_EXPLAIN", "claude-haiku-5-5")
MODEL_QUESTIONS = os.environ.get("MODEL_QUESTIONS", "claude-haiku-5-5")
MODEL_GRADING = os.environ.get("MODEL_GRADING", "claude-sonnet-5-5")

# Hard stop for spending: total input+output tokens per (UTC) day. 0 = no limit.
DAILY_TOKEN_LIMIT = int(os.environ.get("DAILY_TOKEN_LIMIT", "0") or 0)

# Optional price table so the usage screen can show an estimated cost.
# JSON like {"claude-haiku-5-5": [input_usd_per_million, output_usd_per_million]}
try:
    PRICES = json.loads(os.environ.get("MODEL_PRICES", "") or "{}")
except json.JSONDecodeError:
    PRICES = {}

# --- Storage / limits -------------------------------------------------------
DB_PATH = Path(os.environ.get("STUDY_DB", BASE_DIR / "data" / "study.db"))
MAX_UPLOAD_MB = int(os.environ.get("MAX_UPLOAD_MB", "40"))
