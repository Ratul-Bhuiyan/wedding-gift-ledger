"""Settings. Read from environment / .env. SHARED FILE: change only via a team PR."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR / ".env")

DB_PATH = Path(os.getenv("DB_PATH", BASE_DIR / "data" / "ledger.db"))
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", BASE_DIR / "data" / "uploads"))

# Google Gemini free tier (photo reading). Leave the key empty to disable photo upload;
# typed notes still work. Model names change over time, so check Google AI Studio.
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

WEDDING_NAME = os.getenv("WEDDING_NAME", "Farhana's wedding")
# ISO date, e.g. 2026-11-20. Empty = use the day the gift is saved.
WEDDING_DATE = os.getenv("WEDDING_DATE", "")

# Sign-off on thank-you messages
FAMILY_EN = os.getenv("FAMILY_EN", "Farhana's family")
FAMILY_BN = os.getenv("FAMILY_BN", "ফারহানার পরিবার")
