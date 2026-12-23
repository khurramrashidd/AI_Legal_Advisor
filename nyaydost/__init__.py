"""NyayDost: Indian law in plain words, for everyone. By Ibtidaa Tech.

General information, not legal advice. The text of the laws comes from official government
publications; the explanations are our own."""

import os
from pathlib import Path

APP_NAME = "NyayDost"
APP_VERSION = "1.0.0"
REPO_URL = "https://github.com/khurramrashidd/AI_Legal_Advisor"
DEFAULT_URL = "https://ai-legal-advisor-rha6.onrender.com"


def _app_url() -> str:
    """The public address. Render sets RENDER_EXTERNAL_URL for every service."""
    url = os.environ.get("NYAYDOST_APP_URL", "").strip() or os.environ.get("RENDER_EXTERNAL_URL", "").strip()
    return (url or DEFAULT_URL).rstrip("/")


APP_URL = _app_url()
ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
FONTS = ROOT / "assets" / "fonts"
STATIC = ROOT / "static"
CHECKED = "23 December 2026"  # the day the guides, fees, time limits and helplines were last checked
AUTHOR = "Khurram Rashid"
COMPANY = {
    "name": "Ibtidaa Tech",
    "tagline": "From Beginning to Impact",
    "website": "https://ibtidaatech.com",
    "email": "ibtidaatech@gmail.com",
    "linkedin": "https://www.linkedin.com/company/ibtidaatech/",
    "youtube": "https://www.youtube.com/@IbtidaaTech",
}
SISTER_APPS = {
    "FactDost": "https://factdost.streamlit.app",
    "SubsidySaathi": "https://one-subsidy-awareness-app.onrender.com",
    "PadhaiDost": "https://four-learningversity.onrender.com",
}


def tr(texts, lang: str = "en") -> str:
    """Pick one language from an (English, Hindi, Urdu) tuple."""
    if isinstance(texts, str):
        return texts
    return texts[{"en": 0, "hi": 1, "ur": 2}.get(lang, 0)] or texts[0]
