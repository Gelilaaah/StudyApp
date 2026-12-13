"""Settings, read from environment variables and an optional .env file."""
import json
import logging
import os
import secrets
from pathlib import Path

log = logging.getLogger("studylight.config")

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
MODEL_SUMMARY = os.environ.get("MODEL_SUMMARY", "claude-haiku-5-5")
MODEL_FLASHCARDS = os.environ.get("MODEL_FLASHCARDS", "claude-haiku-5-5")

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

# Original uploads are kept here, one folder per user: <UPLOAD_DIR>/<user_id>/<uuid>.<ext>.
UPLOAD_DIR = Path(os.environ.get("UPLOAD_DIR", BASE_DIR / "data" / "uploads"))

# Path to LibreOffice's `soffice` binary, used to convert legacy .doc/.ppt (Phase 3).
SOFFICE_PATH = os.environ.get("SOFFICE_PATH", "soffice").strip() or "soffice"

# --- Auth -------------------------------------------------------------------
# Signed bearer tokens are plain HS256 JWTs built with the standard library
# (see auth.py), so no extra dependency is required. Set JWT_SECRET in .env for
# any real deployment: without it a fresh random secret is generated on every
# start, which logs everyone out on restart.
JWT_SECRET = os.environ.get("JWT_SECRET", "").strip()
if not JWT_SECRET:
    JWT_SECRET = secrets.token_urlsafe(48)
    log.warning("JWT_SECRET is not set; using a random per-process secret (sessions reset on restart).")

# How long a login token stays valid, in hours.
TOKEN_TTL_HOURS = int(os.environ.get("TOKEN_TTL_HOURS", "720") or 720)   # 30 days

# Minimum password length accepted at registration.
MIN_PASSWORD_LEN = int(os.environ.get("MIN_PASSWORD_LEN", "8") or 8)
