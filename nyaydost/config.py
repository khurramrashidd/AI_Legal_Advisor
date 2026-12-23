"""Settings, all from environment variables (Render: Environment tab). Every variable is
optional. With none set, NyayDost runs on SQLite, the AI starts with a free no-key
service, and sign-in is off. GEMINI_API_KEY, GEMINI_API_KEY_2 and GEMINI_API_KEY_3 are tried
one after another."""

from __future__ import annotations

import base64
import json
import os

from . import ROOT


def get_secret(name: str, default: str = "") -> str:
    return os.environ.get(name, "").strip() or default


def _int(name: str, default: int) -> int:
    try:
        return int(get_secret(name, str(default)))
    except ValueError:
        return default


def _flag(name: str) -> bool:
    return get_secret(name).lower() in ("1", "true", "yes", "on")


def ai_offline() -> bool:
    """NYAYDOST_AI_OFFLINE=1 skips every AI service (built-in answers only). The tests set it."""
    return _flag("NYAYDOST_AI_OFFLINE")


def net_offline() -> bool:
    """NYAYDOST_NET_OFFLINE=1 never fetches judgments. The tests set it."""
    return _flag("NYAYDOST_NET_OFFLINE")


def dev_login() -> bool:
    """NYAYDOST_DEV_LOGIN=1 allows a test sign-in on your own computer. Ignored on Render."""
    return _flag("NYAYDOST_DEV_LOGIN") and not get_secret("RENDER")


# ------------------------------------------------------------------ AI keys (all optional, free tiers)
def pollinations_key() -> str:
    return get_secret("POLLINATIONS_API_KEY")


def cloudflare() -> tuple[str, str]:
    return get_secret("CLOUDFLARE_ACCOUNT_ID"), get_secret("CLOUDFLARE_API_TOKEN")


def groq_key() -> str:
    return get_secret("GROQ_API_KEY")


def gemini_keys() -> list[str]:
    keys = [get_secret(n) for n in ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3")]
    return list(dict.fromkeys(k for k in keys if k))


def openrouter_key() -> str:
    return get_secret("OPENROUTER_API_KEY")


GEMINI_MODEL = lambda: get_secret("GEMINI_MODEL", "gemini-3.6-flash")  # noqa: E731
GROQ_MODEL = lambda: get_secret("GROQ_MODEL", "openai/gpt-oss-20b")  # noqa: E731
CF_TEXT_MODEL = lambda: get_secret("CLOUDFLARE_TEXT_MODEL", "@cf/meta/llama-3.1-8b-instruct-fp8")  # noqa: E731
POLLINATIONS_MODEL = lambda: get_secret("POLLINATIONS_TEXT_MODEL", "openai")  # noqa: E731
OPENROUTER_MODEL = lambda: get_secret("OPENROUTER_MODEL", "openrouter/free")  # noqa: E731
POLLINATIONS_GAP_KEYLESS = 15.5
POLLINATIONS_GAP_KEY = 1.0
POLLINATIONS_MAX_WAIT = _int("NYAYDOST_POLLINATIONS_MAX_WAIT", 20)

# ------------------------------------------------------------------ limits per visitor per hour
LIMITS = {
    "ai": _int("NYAYDOST_AI_PER_HOUR", 25),
    "ask": _int("NYAYDOST_ASKS_PER_HOUR", 80),
    "file": _int("NYAYDOST_FILES_PER_HOUR", 25),  # uploads that are read
    "doc": _int("NYAYDOST_DOCS_PER_HOUR", 60),
    "judg": _int("NYAYDOST_JUDGMENT_SEARCHES_PER_HOUR", 200),
    "load": _int("NYAYDOST_COURT_LISTS_PER_HOUR", 12),  # High Court lists fetched for one visitor
    "login": _int("NYAYDOST_LOGIN_PER_HOUR", 20),
    "post": _int("NYAYDOST_POSTS_PER_HOUR", 8),  # feedback and removal requests
    "sync": _int("NYAYDOST_SYNCS_PER_HOUR", 300),
    "api": _int("NYAYDOST_API_PER_HOUR", 400),
}
CLOUD_TEXT_PER_DAY = _int("NYAYDOST_CLOUD_TEXT_PER_DAY", 700)

# ------------------------------------------------------------------ judgments (open data, CC BY 4.0)
SC_BASE = get_secret("NYAYDOST_SC_BASE", "https://indian-supreme-court-judgments.s3.ap-south-1.amazonaws.com").rstrip("/")
HC_BASE = get_secret("NYAYDOST_HC_BASE", "https://indian-high-court-judgments.s3.ap-south-1.amazonaws.com").rstrip("/")
INDEX_URL = get_secret("NYAYDOST_INDEX_URL", "https://github.com/khurramrashidd/AI_Legal_Advisor/releases/download/judgment-index/sc-index.db.gz")
CACHE_DIR = get_secret("NYAYDOST_CACHE", str(ROOT / "instance" / "judgments"))
HC_MAX_MB = _int("NYAYDOST_HC_MAX_MB", 40)  # the biggest High Court list this server will fetch
HC_KEEP = _int("NYAYDOST_HC_KEEP", 5)  # lists kept on disk at the same time

# ------------------------------------------------------------------ storage
DB_PATH = get_secret("NYAYDOST_DB", str(ROOT / "instance" / "nyaydost.db"))
FIRESTORE_APP = get_secret("NYAYDOST_FIRESTORE_APP", "nyaydost")  # folder inside apps/


def _json_env(name: str) -> dict | None:
    raw = get_secret(name)
    if not raw:
        return None
    try:
        if not raw.lstrip().startswith("{"):
            raw = base64.b64decode(raw).decode("utf-8")
        return json.loads(raw)
    except (ValueError, UnicodeDecodeError):
        return None


def firebase_service_account() -> dict | None:
    data = _json_env("FIREBASE_SERVICE_ACCOUNT")
    return data if data and data.get("type") == "service_account" else None


def firebase_web_config() -> dict | None:
    data = _json_env("FIREBASE_WEB_CONFIG")
    return data if data and data.get("apiKey") and data.get("projectId") else None


def admin_emails() -> set[str]:
    raw = get_secret("NYAYDOST_ADMIN_EMAILS", "khurramrashid0786@gmail.com")
    return {e.strip().lower() for e in raw.split(",") if e.strip()}


def secret_key_env() -> str:
    return get_secret("SECRET_KEY")
