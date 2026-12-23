"""Flask app for NyayDost: pages, tools, accounts and the JSON API.

Papers that people upload are read in memory and never stored. Text goes to an AI service only after the
person has seen the version with personal details hidden and has pressed the AI button."""

from __future__ import annotations

import hashlib
import json
import re
import secrets
from datetime import timedelta
from functools import wraps
from urllib.parse import quote

from flask import Blueprint, Flask, Response, abort, current_app, flash, g, jsonify, redirect, render_template, request, send_from_directory, session, url_for

from . import (
    APP_NAME,
    APP_URL,
    APP_VERSION,
    AUTHOR,
    CHECKED,
    COMPANY,
    DATA,
    REPO_URL,
    ROOT,
    SISTER_APPS,
    STATIC,
    ask,
    calc,
    config,
    docs,
    export,
    judgments,
    landmarks,
    law,
    llm,
    md,
    reader,
    rights,
    study,
    tr,
)
from . import services as sv
from .guard import UsageGuard
from .guides import AREAS, GUIDES, by_area
from .redact import redact
from .store import SQLiteBackend, Store, firestore_from_service_account

web = Blueprint("web", __name__)
api = Blueprint("api", __name__, url_prefix="/api")
LANGS = {"en": "English", "hi": "हिन्दी", "ur": "اردو"}
SPEECH = {"en": "en-IN", "hi": "hi-IN", "ur": "ur-IN"}
BY = {"pollinations": "Pollinations AI", "cloudflare": "Cloudflare AI", "groq": "Groq AI", "gemini": "Gemini AI", "openrouter": "OpenRouter AI"}

ERRORS = {
    "err_login": ("Sign-in did not work. Please try again.", "साइन-इन नहीं हुआ। दोबारा कोशिश कीजिए।", "سائن اِن نہیں ہوا۔ دوبارہ کوشش کریں۔"),
    "err_blocked": ("This account is blocked. Write to ibtidaatech@gmail.com.", "यह खाता बंद है। ibtidaatech@gmail.com पर लिखिए।", "یہ اکاؤنٹ بند ہے۔ ibtidaatech@gmail.com پر لکھیں۔"),
    "err_name": ("Enter a name of at least 2 letters, without links or phone numbers.", "कम से कम 2 अक्षर का नाम लिखिए, बिना लिंक या फ़ोन नंबर।", "کم از کم 2 حروف کا نام لکھیں، بغیر لنک یا فون نمبر۔"),
    "err_form": ("Something in the form is missing or wrong.", "फ़ॉर्म में कुछ छूटा या ग़लत है।", "فارم میں کچھ رہ گیا یا غلط ہے۔"),
    "err_date": ("Check the dates and numbers. One of them is missing or not possible.", "तारीख़ और संख्या देखिए। कोई छूटी है या संभव नहीं।", "تاریخ اور نمبر دیکھیں۔ کوئی رہ گیا ہے یا ممکن نہیں۔"),
    "err_short": ("Write a little more, so that we can help.", "थोड़ा और लिखिए, ताकि मदद हो सके।", "تھوڑا اور لکھیں، تاکہ مدد ہو سکے۔"),
    "err_full": ("Your case file is full. Delete an old case first.", "आपकी केस फ़ाइल भर गई है। पहले पुराना मामला हटाइए।", "آپ کی کیس فائل بھر گئی ہے۔ پہلے پرانا معاملہ ہٹائیں۔"),
    "err_big": ("The file is more than 8 MB. Send a smaller one.", "फ़ाइल 8 MB से बड़ी है। छोटी भेजिए।", "فائل 8 MB سے بڑی ہے۔ چھوٹی بھیجیں۔"),
    "err_file": ("This file could not be opened. It may be damaged.", "यह फ़ाइल नहीं खुली। शायद ख़राब है।", "یہ فائل نہیں کھلی۔ شاید خراب ہے۔"),
    "err_locked": ("This PDF has a password. Remove it and try again.", "इस PDF पर पासवर्ड है। हटाकर फिर भेजिए।", "اس PDF پر پاس ورڈ ہے۔ ہٹا کر پھر بھیجیں۔"),
    "err_scan": ("No readable text was found. A scanned paper is only a picture: type or paste its text below.", "पढ़ने लायक़ टेक्स्ट नहीं मिला। स्कैन काग़ज़ सिर्फ़ तस्वीर है: उसका टेक्स्ट नीचे लिखिए या चिपकाइए।", "پڑھنے لائق متن نہیں ملا۔ اسکین کاغذ صرف تصویر ہے: اس کا متن نیچے لکھیں یا چسپاں کریں۔"),
    "err_photo": ("Photos cannot be read here. On most phones you can press the text in a photo, copy it and paste it below.", "यहाँ फ़ोटो नहीं पढ़ी जाती। ज़्यादातर फ़ोन में फ़ोटो का टेक्स्ट दबाकर कॉपी कर सकते हैं, उसे नीचे चिपकाइए।", "یہاں تصویر نہیں پڑھی جاتی۔ زیادہ تر فون میں تصویر کا متن دبا کر کاپی کر سکتے ہیں، اسے نیچے چسپاں کریں۔"),
    "err_type": ("Send a PDF, a Word file (.docx) or a text file.", "PDF, Word (.docx) या टेक्स्ट फ़ाइल भेजिए।", "PDF، Word (.docx) یا ٹیکسٹ فائل بھیجیں۔"),
    "err_judgment": ("The judgment could not be fetched right now. Open the PDF directly or try again.", "अभी फ़ैसला नहीं मिल सका। PDF सीधे खोलिए या फिर कोशिश कीजिए।", "ابھی فیصلہ نہیں مل سکا۔ PDF سیدھا کھولیں یا پھر کوشش کریں۔"),
    "err_judgment_big": ("This judgment is too long to read here. Open the PDF.", "यह फ़ैसला यहाँ पढ़ने के लिए बहुत लंबा है। PDF खोलिए।", "یہ فیصلہ یہاں پڑھنے کے لیے بہت لمبا ہے۔ PDF کھولیں۔"),
    "err_ai": ("No AI service answered just now. The information above is complete without it. Try again in a few minutes.", "अभी किसी AI सेवा ने जवाब नहीं दिया। ऊपर की जानकारी उसके बिना भी पूरी है। कुछ मिनट बाद कोशिश कीजिए।", "ابھی کسی AI سروس نے جواب نہیں دیا۔ اوپر کی معلومات اس کے بغیر بھی پوری ہے۔ چند منٹ بعد کوشش کریں۔"),
    "limit": ("Too many tries. Please wait about {m} minutes.", "बहुत ज़्यादा कोशिशें। लगभग {m} मिनट रुकिए।", "بہت زیادہ کوششیں۔ تقریباً {m} منٹ رکیں۔"),
    "need_login": ("Please sign in first.", "पहले साइन-इन कीजिए।", "پہلے سائن اِن کریں۔"),
}


# ------------------------------------------------------------------ helpers
def lang() -> str:
    return getattr(g, "lang", "en")


def L(en: str, hi: str, ur: str) -> str:  # noqa: N802
    return tr((en, hi, ur), lang())


def store() -> Store:
    return current_app.extensions["nd_store"]


def guard() -> UsageGuard:
    return current_app.extensions["nd_guard"]


def address() -> str:
    """The visitor's address. On Render the proxy sets CF-Connecting-IP and X-Forwarded-For."""
    fwd = [x.strip() for x in request.headers.get("X-Forwarded-For", "").split(",") if x.strip()]
    if fwd and config.get_secret("RENDER"):
        return request.headers.get("CF-Connecting-IP", "").strip() or fwd[0]
    return request.remote_addr or "unknown"


def sc() -> judgments.SupremeCourt:
    return current_app.extensions["nd_sc"]


def hc() -> judgments.HighCourts:
    return current_app.extensions["nd_hc"]


def err(key: str, **p) -> str:
    return tr(ERRORS.get(key, ERRORS["err_form"]), lang()).format(**p)


class Limited(Exception):
    pass


def use(action: str) -> None:
    if not guard().try_use(address(), action):
        raise Limited(action)


def ai_ok() -> bool:
    """True while this visitor still has AI uses this hour; after that the built-in answer is used."""
    return guard().try_use(address(), "ai")


def cloud() -> bool:
    return guard().allow_daily("cloud_text")


def current_user() -> dict | None:
    u = store().get("users", session.get("uid"))
    if u and u.get("blocked"):
        session.clear()
        return None
    return u


def login_required(fn):
    @wraps(fn)
    def inner(*a, **kw):
        if not g.user:
            flash(err("need_login"), "info")
            return redirect(url_for("web.login", next=request.path))
        return fn(*a, **kw)
    return inner


def admin_required(fn):
    @wraps(fn)
    def inner(*a, **kw):
        if not g.user or not g.user.get("admin"):
            abort(403)
        return fn(*a, **kw)
    return inner


def csrf_token() -> str:
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(24)
    return session["csrf"]


def safe_next(target: str | None, default: str = "/account") -> str:
    if target and target.startswith("/") and not target.startswith("//") and "\\" not in target and "\n" not in target and "\t" not in target:
        return target
    return default


def lang_url(code: str) -> str:
    args = {k: v for k, v in request.args.items() if k != "lang"} | {"lang": code}
    return request.path + "?" + "&".join(f"{quote(k)}={quote(str(v))}" for k, v in args.items())



def form() -> dict:
    return {k: v for k, v in request.form.items() if k != "csrf"}


def piece(name: str, extra: dict | None = None, **ctx):
    return jsonify(ok=True, html=render_template("out.html", piece=name, **ctx), **(extra or {}))


def fail(key: str, code: int = 400, **p):
    return jsonify(ok=False, error=err(key, **p)), code


def _file(data, mime: str, name: str) -> Response:
    return Response(data, mimetype=mime, headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "private, no-store"})



# ------------------------------------------------------------------ app
def _make_store(app: Flask) -> Store:
    if app.config.get("STORE") is not None:
        return app.config["STORE"]
    info = config.firebase_service_account()
    if info:
        try:
            return Store(firestore_from_service_account(info, config.FIRESTORE_APP))
        except Exception as exc:  # noqa: BLE001 - a bad key must not take the site down
            app.logger.error("Firestore unavailable, using SQLite: %s", exc)
    return Store(SQLiteBackend(config.DB_PATH))


def _secret_key(st: Store) -> str:
    if config.secret_key_env():
        return config.secret_key_env()
    meta = st.get("meta", "secret")
    if meta and meta.get("key"):
        return meta["key"]
    key = secrets.token_hex(32)
    st.insert("meta", {"key": key}, "secret")
    return key


def _asset_version() -> str:
    h = hashlib.sha1()
    for path in sorted([*(STATIC / "css").glob("*.css"), *(STATIC / "js").glob("*.js")]):
        h.update(path.read_bytes())
    return h.hexdigest()[:10]


def show_day(v) -> str:
    """2026-12-23 or a date -> 23 December 2026, in the page language."""
    v = str(v or "")
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", v):
        return v
    y, m, d = v.split("-")
    return f"{int(d)} {MONTHS[lang()][int(m) - 1]} {y}"


MONTHS = {"en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"], "hi": ["जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"],
          "ur": ["جنوری", "فروری", "مارچ", "اپریل", "مئی", "جون", "جولائی", "اگست", "ستمبر", "اکتوبر", "نومبر", "دسمبر"]}


def tab_url(**kw) -> str:
    args = {**request.args.to_dict(), **{k: v for k, v in kw.items()}}
    return request.path + "?" + "&".join(f"{quote(k)}={quote(str(v))}" for k, v in args.items() if v not in ("", None))


def X(*x):  # noqa: N802 - a three-language text chosen later
    return x


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(APP_NAME, root_path=str(ROOT), static_folder="static", template_folder="templates")
    app.config.update(MAX_CONTENT_LENGTH=9 * 1024 * 1024, MAX_FORM_MEMORY_SIZE=4 * 1024 * 1024, SEND_FILE_MAX_AGE_DEFAULT=86400, SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_HTTPONLY=True, PERMANENT_SESSION_LIFETIME=timedelta(days=90))
    if test_config:
        app.config.update(test_config)
    app.json.ensure_ascii = False
    app.json.sort_keys = False
    st = _make_store(app)
    app.extensions["nd_store"] = st
    app.extensions["nd_guard"] = app.config.get("GUARD") or UsageGuard()
    app.extensions["nd_asset"] = _asset_version()
    app.secret_key = _secret_key(st)
    app.extensions["nd_sc"] = app.config.get("SC") or judgments.SupremeCourt()
    app.extensions["nd_hc"] = app.config.get("HC") or judgments.HighCourts()
    app.config["SESSION_COOKIE_SECURE"] = bool(config.get_secret("RENDER")) and not app.config.get("TESTING")
    app.jinja_env.filters["md"] = md.render
    app.jinja_env.filters["rs"] = docs.money
    app.jinja_env.filters["day"] = show_day
    app.jinja_env.filters["num"] = lambda v: f"{v:,}"

    @app.before_request
    def _before():
        chosen = request.args.get("lang", "")
        if chosen not in LANGS:
            chosen = request.cookies.get("lang", "")
        if chosen not in LANGS:
            chosen = request.accept_languages.best_match(list(LANGS)) or "en"
        g.lang = chosen
        if request.path.startswith("/static/"):
            return
        g.user = None if request.path.startswith("/api/") else current_user()
        if not app.config.get("TESTING"):
            sc().start()  # returns at once; fills or refreshes the judgment index in the background
        if request.method == "POST" and not request.path.startswith("/api/"):
            sent = request.headers.get("X-CSRF") or request.form.get("csrf") or ""
            if not session.get("csrf") or not secrets.compare_digest(sent.encode(), session["csrf"].encode()):
                abort(400)

    @app.after_request
    def _after(resp: Response):
        if request.args.get("lang") in LANGS:
            resp.set_cookie("lang", request.args["lang"], max_age=60 * 60 * 24 * 365, samesite="Lax")
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        resp.headers.setdefault("Permissions-Policy", "microphone=(self), camera=(), geolocation=()")
        if request.path.startswith("/api/"):
            resp.headers["Access-Control-Allow-Origin"] = "*"
            resp.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
        elif not request.path.startswith("/static/") and (g.get("user") or request.method == "POST" or request.path.startswith(("/me/", "/account", "/admin"))):
            resp.headers["Cache-Control"] = "private, no-store"
        return resp

    @app.context_processor
    def _ctx():
        lg = lang()
        return {"L": L, "tr": lambda x: tr(x, lg), "lang": lg, "dir": "rtl" if lg == "ur" else "ltr", "LANGS": LANGS, "speech_lang": SPEECH[lg], "APP_NAME": APP_NAME, "APP_VERSION": APP_VERSION, "APP_URL": APP_URL, "REPO_URL": REPO_URL, "COMPANY": COMPANY, "AUTHOR": AUTHOR,
                "SISTER_APPS": SISTER_APPS, "CHECKED": CHECKED, "user": g.get("user"), "csrf": csrf_token(), "lang_url": lang_url, "store_kind": store().kind, "ASSET_V": app.extensions["nd_asset"], "BY": BY, "GUIDES": GUIDES, "AREAS": AREAS, "DOCS": docs.DOCS, "R": rights, "ACTS": law.NAMES, "ABOUT": law.ABOUT, "SHORT": law.SHORT,
                "google_config": config.firebase_web_config() if config.firebase_service_account() else None, "dev_login": config.dev_login(), "whatsapp": lambda t: f"https://wa.me/?text={quote(t)}", "is_article": lambda a: a in ("COI", "LIM"), "tab_url": tab_url}

    pages = {400: (X("That page has expired", "यह पेज पुराना हो गया", "یہ صفحہ پرانا ہو گیا"), X("Go back, reload the page and try again.", "पीछे जाकर पेज दोबारा खोलिए।", "پیچھے جا کر صفحہ دوبارہ کھولیں۔")),
             403: (X("Not allowed", "अनुमति नहीं", "اجازت نہیں"), X("This page is for the admin.", "यह पेज एडमिन के लिए है।", "یہ صفحہ ایڈمن کے لیے ہے۔")),
             404: (X("Page not found", "पेज नहीं मिला", "صفحہ نہیں ملا"), X("The link may be old, or the owner switched it off.", "लिंक पुराना हो सकता है, या मालिक ने बंद कर दिया।", "لنک پرانا ہو سکتا ہے، یا مالک نے بند کر دیا۔")),
             405: (X("Not possible", "यह संभव नहीं", "یہ ممکن نہیں"), X("Start again from the home page.", "मुख्य पेज से फिर शुरू कीजिए।", "مرکزی صفحے سے پھر شروع کریں۔")),
             413: (ERRORS["err_big"], X("", "", "")), 500: (X("Something broke", "कुछ गड़बड़ हो गई", "کچھ خرابی ہو گئی"), X("Please try again in a minute.", "एक मिनट बाद कोशिश कीजिए।", "ایک منٹ بعد کوشش کریں۔"))}

    def make(code):
        def handler(e):
            title, text = (tr(x, lang()) for x in pages[code])
            if wants_json():
                return jsonify(ok=False, error=f"{title}. {text}".strip()), code
            return render_template("error.html", code=code, title=title, text=text), code
        return handler

    for code in pages:
        app.register_error_handler(code, make(code))

    @app.errorhandler(Limited)
    def _limited(e):
        msg = err("limit", m=guard().minutes_until_free(address(), str(e)))
        return (jsonify(ok=False, error=msg), 429) if wants_json() else (render_template("error.html", code=429, title=msg, text=""), 429)

    @app.errorhandler(sv.Problem)
    def _problem(e):
        msg = err(e.key, **e.params)
        if wants_json():
            return jsonify(ok=False, error=msg), 400
        flash(msg, "error")
        return redirect(safe_next(request.form.get("back"), "/"))

    app.register_blueprint(web)
    app.register_blueprint(api)
    return app


def wants_json() -> bool:
    return request.path.startswith(("/api/", "/do/", "/me/")) or request.is_json





def pick(value, allowed, default=""):
    return value if value in allowed else default


def ai_name(provider: str) -> str:
    return BY.get(provider, "AI")


# ================================================================== home, wizard, answers
@web.get("/")
def home():
    return render_template("home.html", areas=by_area(), news=sv.notices(store())[:3], n_sections=len(law.library().sec), sc=sc().status(), cases=landmarks.CASES[:0])


@web.get("/start")
def start():
    """Three questions, then the right guide with the time limit worked out."""
    area, key, when = pick(request.args.get("area"), AREAS), pick(request.args.get("g"), GUIDES), sv.clean(request.args.get("when"), 10)
    q = sv.clean(request.args.get("q"), 300)
    if q and not key:
        found = law.topics(q, 4)
        return render_template("start.html", step=2, area="", found=[GUIDES[k] for k, _ in found], q=q)
    if not key:
        return render_template("start.html", step=2 if area else 1, area=area, found=by_area().get(area, []), q="")
    guide = GUIDES[key]
    due = None
    if when or request.args.get("skip"):
        matter = {"consumer": "consumer", "builder": "consumer", "medical": "consumer", "lent": "money", "deposit": "contract", "accident": "accident", "wages": "wages", "posh": "posh", "eviction": "thrown_out"}.get(key)
        if when and matter:
            try:
                due = calc.deadline(matter, when, sv.today())
            except calc.BadInput:
                flash(err("err_date"), "error")
        return render_template("start.html", step=4, area=guide["area"], g=guide, due=due, when=when)
    return render_template("start.html", step=3, area=guide["area"], g=guide)


@web.get("/ask")
def ask_page():
    return render_template("ask.html", q=sv.clean(request.args.get("q"), 600), others=ask.OTHERS)


@web.post("/do/ask")
def do_ask():
    use("ask")
    f = form()
    q = sv.clean(f.get("q"), 1500)
    if len(q) < 6:
        return fail("err_short")
    country = pick(f.get("country"), ["India", *ask.OTHERS], "India")
    a = ask.answer(q, lang(), country, sv.clean(f.get("place"), 80), f.get("ai") == "1" and ai_ok(), cloud)
    share = f"{q[:140]}\n\n{ask.plain_answer(a, lang())[:1200]}\n{APP_URL}/ask"
    return piece("answer", a=a, by=ai_name(a.provider), wanted=f.get("ai") == "1", share=redact(share)[0])


# ================================================================== guides, rights, words, help
@web.get("/guides")
@web.get("/navigator")  # the old address of this page
def guides_page():
    return render_template("guides.html", areas=by_area())


@web.get("/guides/<key>")
def guide_page(key: str):
    guide = GUIDES.get(key) or abort(404)
    lib = law.library()
    return render_template("guide.html", g=guide, secs=[lib.get(*s) for s in guide["sections"]], cases=[c for c in landmarks.CASES if set(c["law"]) & set(guide["sections"][:6])][:5], news=[n for n in sv.notices(store()) if key in n.get("guides", [])])


@web.get("/rights")
def rights_page():
    return render_template("rights.html")


@web.get("/emergency")
def emergency():
    return render_template("emergency.html")


@web.get("/words")
def words():
    return render_template("words.html")


@web.get("/free-lawyer")
def free_lawyer():
    return render_template("lawyer.html", states=[*rights.AID_INCOME])


@web.post("/do/lawyer")
def do_lawyer():
    f = form()
    groups = [k for k, _ in rights.AID_GROUPS if k in request.form.getlist("group")]
    state = pick(f.get("state"), rights.AID_INCOME)
    try:
        income = calc.num(f["income"], "income") if f.get("income", "").strip() else None
    except calc.BadInput:
        return fail("err_date")
    limit = rights.AID_INCOME.get(state)
    by_income = income is not None and limit is not None and income < limit
    if not groups and not by_income and (income is None or not state):
        return fail("err_form")
    return piece("lawyer", groups=[dict(rights.AID_GROUPS)[k] for k in groups], state=state, limit=limit, by_income=by_income, income=income)


# ================================================================== documents
@web.get("/documents")
@web.get("/drafter")  # the old address of this page
def documents():
    return render_template("documents.html", others=ask.OTHERS)


@web.get("/documents/<key>")
def document(key: str):
    d = docs.DOCS.get(key) or abort(404)
    return render_template("document.html", d=d, value={**docs.DEFAULTS, **({"phone": "", "name": ""})}, guide=GUIDES.get(d["guide"]))


def _doc(key: str) -> tuple[list, str, str]:
    d = docs.DOCS.get(key) or abort(404)
    lg = pick(request.form.get("doc_lang"), LANGS, lang())
    return docs.build(key, form(), lg, sv.today()), lg, d["title"][0]


@web.post("/do/doc/<key>")
def do_doc(key: str):
    use("doc")
    lines, lg, _ = _doc(key)
    return piece("doc", lines=lines, lg=lg, key=key, text=docs.plain(lines), blanks=sum(t.count(docs.BLANK) for _, t in lines))


def _send(lines: list, lg: str, title: str, kind: str) -> Response:
    name = re.sub(r"[^A-Za-z0-9 ]", "", title).strip().replace(" ", "-") or "document"
    if kind == "docx":
        return _file(export.to_docx(lines, lg, title), "application/vnd.openxmlformats-officedocument.wordprocessingml.document", f"{name}.docx")
    return _file(export.to_pdf(lines, lg, title), "application/pdf", f"{name}.pdf")


@web.post("/documents/<key>/file.<any(pdf, docx):kind>")
def doc_file(key: str, kind: str):
    use("doc")
    lines, lg, title = _doc(key)
    return _send(lines, lg, title, kind)


@web.post("/do/draft")
def do_draft():
    use("ask")
    f = form()
    kind, details = sv.clean(f.get("kind"), 120), sv.clean(f.get("details"), 4000)
    if len(kind) < 3 or len(details) < 20:
        return fail("err_short")
    lg = pick(f.get("doc_lang"), LANGS, lang())
    r = ask.draft(kind, details, pick(f.get("country"), ["India", *ask.OTHERS], "India"), lg, cloud) if ai_ok() else None
    if not r:
        return fail("err_ai", 503)
    return piece("draft", text=r.text.strip(), lg=lg, title=kind, by=ai_name(r.provider))


@web.post("/file/text.<any(pdf, docx):kind>")
def text_file(kind: str):
    use("doc")
    text = sv.clean(request.form.get("text"), 20000)
    if len(text) < 20:
        raise sv.Problem("err_short")
    return _send(docs.from_text(text), pick(request.form.get("doc_lang"), LANGS, "en"), sv.clean(request.form.get("title"), 60) or "Draft", kind)


# ================================================================== reading papers
def _paper(field: str = "file", area: str = "text") -> str:
    up = request.files.get(field)
    if up and up.filename:
        try:
            return reader.read(up.filename, up.read(reader.MAX_BYTES + 1))
        except reader.Unreadable as exc:
            raise sv.Problem(exc.key) from exc
    text = sv.clean(request.form.get(area), reader.MAX_CHARS)
    if len(text) < 40:
        raise sv.Problem("err_short")
    return text


@web.get("/read")
def read_page():
    return render_template("read.html")


@web.post("/do/read")
def do_read():
    use("file")
    text = _paper()
    names = [x for x in re.split(r"[,\n،]", sv.clean(request.form.get("names"), 300)) if x.strip()]
    hidden, count = redact(text, names)
    return piece("read", e=reader.explain(text), hidden=hidden[:16000], count=sum(count.values()))


@web.post("/do/read-ai")
def do_read_ai():
    use("ask")
    text = sv.clean(request.form.get("hidden"), 16000)
    if len(text) < 40:
        return fail("err_short")
    r = ask.explain_paper(redact(text)[0], lang(), cloud) if ai_ok() else None
    return piece("aitext", text=r.text, by=ai_name(r.provider), note="paper") if r else fail("err_ai", 503)


@web.get("/compare")
def compare_page():
    return render_template("compare.html")


@web.post("/do/compare")
def do_compare():
    use("file")
    return piece("compare", c=reader.compare(_paper("file_a", "text_a"), _paper("file_b", "text_b")))


@web.get("/check-notice")
def notice_page():
    return render_template("notice.html")


@web.post("/do/notice")
def do_notice():
    use("file")
    up = request.files.get("file")
    text = _paper() if up and up.filename else sv.clean(request.form.get("text"), 20000)
    ticks = " ".join(request.form.getlist("sign"))
    if len(text) < 15 and not ticks:
        return fail("err_short")
    return piece("notice", n=reader.check_notice(text + "\n" + ticks))


# ================================================================== the law
@web.get("/law")
def law_page():
    lib = law.library()
    q, act = sv.clean(request.args.get("q"), 200), pick(request.args.get("act"), law.NAMES)
    return render_template("law.html", q=q, act=act, hits=lib.search(q, 25, act) if q else [], counts={a: len(v) for a, v in lib.order.items()}, editions={a: v[2] for a, v in lib.acts.items()})


@web.get("/law/<act>")
def act_page(act: str):
    act = act.upper()
    lib = law.library()
    if act not in lib.order:
        abort(404)
    groups: list[tuple[str, list]] = []
    for n in lib.order[act]:
        s = lib.sec[(act, n)]
        if not groups or groups[-1][0] != s["chapter"]:
            groups.append((s["chapter"], []))
        groups[-1][1].append(s)
    return render_template("act.html", act=act, groups=groups, edition=lib.acts[act][2])


@web.get("/law/<act>/<no>")
def section_page(act: str, no: str):
    lib = law.library()
    s = lib.get(act, no) or abort(404)
    prev, nxt = lib.neighbours(s["act"], s["no"])
    ref = (s["act"], s["no"])
    return render_template("section.html", s=s, notes=law.notes(s), prev=prev, nxt=nxt, olds=lib.olds(*ref), off=lib.offence(s["no"]) if s["act"] == "BNS" else [], edition=lib.acts[s["act"]][2], gs=[x for x in GUIDES.values() if ref in x["sections"]], cases=[c for c in landmarks.CASES if ref in c["law"]])


@web.post("/do/section")
def do_section():
    use("ask")
    s = law.library().get(request.form.get("act", ""), request.form.get("no", ""))
    r = ask.explain_section(s, lang(), cloud) if s and ai_ok() else None
    return piece("aitext", text=r.text, by=ai_name(r.provider), note="section") if r else fail("err_ai", 503)


@web.get("/old-new")
def old_new():
    q, code = sv.clean(request.args.get("q"), 80), pick(request.args.get("code"), ("IPC", "CRPC", "IEA"), "IPC")
    back = request.args.get("back") == "1"
    return render_template("oldnew.html", q=q, code=code, back=back, rows=law.library().convert(code, q, back) if q else [], credit=law.CREDIT_MAP)


# ================================================================== judgments
def page_no() -> int:
    p = request.args.get("page", "1")
    return min(500, max(1, int(p))) if p.isdigit() and len(p) < 5 else 1


@web.get("/judgments")
def judgments_page():
    a = {k: sv.clean(request.args.get(k), 80) for k in ("q", "year", "judge", "result")}
    res = None
    if any(a.values()):
        use("judg")
        res = sc().search(a["q"], a["year"], a["judge"], a["result"], page_no(), sv.hidden_refs(store()))
    return render_template("judgments.html", a=a, res=res, st=sc().status(), courts=judgments.COURTS, official=judgments.OFFICIAL, years=range(sv.today().year, 1949, -1), size=judgments.PAGE)


@web.get("/judgments/high-courts")
def hc_page():
    court = pick(request.args.get("court"), judgments.COURTS)
    benches = judgments.COURTS[court][1] if court else []
    bench = pick(request.args.get("bench"), [b for b, _ in benches], benches[0][0] if len(benches) == 1 else "")
    y = request.args.get("year", "")
    year = int(y) if y.isdigit() and 1950 <= int(y) <= sv.today().year else 0
    a = {k: sv.clean(request.args.get(k), 60) for k in ("q", "judge", "day")}
    state, res = "", None
    if court and bench and year:
        use("judg")
        state = hc().state(court, bench, year)
        if state in ("new", "failed"):
            use("load")
            state = hc().open(court, bench, year)
        if state == "ready":
            res = hc().search(court, bench, year, a["q"], a["judge"], a["day"], page_no(), sv.hidden_refs(store()))
    return render_template("highcourts.html", courts=judgments.COURTS, court=court, bench=bench, benches=benches, year=year, a=a, state=state, res=res, years=range(sv.today().year, 1949, -1), size=judgments.PAGE, official=judgments.OFFICIAL)


@web.get("/judgment/sc/<jid>")
def sc_judgment(jid: str):
    r = sc().get(jid)
    if not r or f"sc:{jid}" in sv.hidden_refs(store()):
        abort(404)
    return render_template("judgment.html", r=r, ref=f"sc:{jid}", court=L("Supreme Court of India", "भारत का सर्वोच्च न्यायालय", "سپریم کورٹ آف انڈیا"), sc=True)


@web.get("/judgment/hc/<court>/<bench>/<int:year>/<file>")
def hc_judgment(court: str, bench: str, year: int, file: str):
    if court not in judgments.COURTS or bench not in [b for b, _ in judgments.COURTS[court][1]] or f"hc:{court}:{bench}:{year}:{file}" in sv.hidden_refs(store()):
        abort(404)
    r = hc().get(court, bench, year, file)
    if not r:
        return redirect(url_for("web.hc_page", court=court, bench=bench, year=year))
    return render_template("judgment.html", r=r, ref=f"hc:{court}:{bench}:{year}:{file}", court=f"{judgments.COURTS[court][0]}, {judgments.bench_name(court, bench)}", sc=False)


def _pdf_of(ref: str) -> str:
    p = ref.split(":")
    if ref in sv.hidden_refs(store()):
        raise sv.Problem("err_judgment")
    if p[0] == "sc" and len(p) == 2 and (r := sc().get(p[1])):
        return r["pdf"]
    if p[0] == "hc" and len(p) == 5 and p[1] in judgments.COURTS and p[2] in [b for b, _ in judgments.COURTS[p[1]][1]] and p[3].isdigit() and (r := hc().get(p[1], p[2], int(p[3]), p[4])):
        return r["pdf"]
    raise sv.Problem("err_judgment")


@web.post("/do/judgment")
def do_judgment():
    use("file")
    try:
        pages = judgments.pdf_text(_pdf_of(request.form.get("ref", "")))
    except reader.Unreadable as exc:
        return fail(exc.key)
    r = ask.explain_judgment(pages, lang(), cloud) if ai_ok() else None
    return piece("judgment", r=r, by=ai_name(r.provider) if r else "", pages=len(pages), orders=judgments.order_part(pages))


@web.get("/landmarks")
def landmark_page():
    return render_template("landmarks.html", cases=landmarks.CASES, topics=landmarks.TOPICS)


@web.get("/landmarks/<slug>")
def landmark(slug: str):
    c = landmarks.BY_SLUG.get(slug) or abort(404)
    lib = law.library()
    return render_template("landmark.html", c=c, rows=sc().landmark(slug), secs=[lib.get(*s) for s in c["law"]], official=judgments.OFFICIAL)


# ================================================================== calculators
@web.get("/calculators")
def calculators():
    return render_template("calculators.html", matters=calc.MATTERS, today=sv.today().isoformat())


@web.post("/do/calc-<kind>")
def do_calc(kind: str):
    f, t = form(), sv.today()
    try:
        if kind == "deadline":
            r = calc.deadline(f.get("matter", ""), f.get("start"), t)
        elif kind == "consumer":
            r = calc.consumer(f.get("paid"))
        elif kind == "gratuity":
            r = calc.gratuity(f.get("wages"), f.get("years"), f.get("months"), f.get("fixed") == "1")
        elif kind == "notice_pay":
            r = calc.dues(f.get("wages"), f.get("last_day"), f.get("notice_days"), f.get("served_days"), f.get("leave_days"), f.get("unpaid_days"))
        elif kind == "rti":
            r = calc.rti(f.get("filed"), f.get("urgent") == "1", f.get("transferred") == "1", f.get("replied"), t)
        elif kind == "cheque":
            r = calc.cheque(f.get("cheque_date"), f.get("memo_date"), f.get("received"))
        elif kind == "bail":
            r = calc.bail(f.get("start"), f.get("serious") == "1", t)
        else:
            abort(404)
    except calc.BadInput:
        return fail("err_date")
    return piece(f"calc_{kind}", r={k: v.isoformat() if hasattr(v, "isoformat") else v for k, v in r.items()}, today=t.isoformat())


# ================================================================== case file, study, public pages
@web.get("/case-file")
def case_file():
    return render_template("casefile.html")


@web.route("/me/file", methods=["GET", "POST"])
def me_file():
    if not g.user:
        return jsonify(ok=False, error=err("need_login")), 401
    if request.method == "GET":
        return jsonify(ok=True, **sv.load_file(g.user))
    use("sync")
    d = request.get_json(silent=True) or {}
    return jsonify(ok=True, **sv.save_file(store(), g.user["id"], d.get("file"), d.get("rev", 0)))


@web.get("/study")
def study_page():
    return render_template("study.html", acts=study.QUIZ_ACTS, cases=landmarks.CASES)


@web.get("/study/quiz")
def study_quiz():
    act, mode = pick(request.args.get("act"), study.QUIZ_ACTS, "BNS"), pick(request.args.get("mode"), study.MODES, "section")
    s = request.args.get("seed", "")
    if not (s.isdigit() and len(s) < 10):
        return redirect(url_for("web.study_quiz", act=act, mode=mode, seed=secrets.randbelow(10**8)))
    return render_template("quiz.html", qs=study.quiz(act, mode, 10, int(s)), act=act, mode=mode)


@web.post("/do/brief")
def do_brief():
    f = form()
    issue, held = sv.clean(f.get("issue"), 1500), sv.clean(f.get("held"), 2500)
    if f.get("slug") not in landmarks.BY_SLUG or len(issue) < 10 or len(held) < 15:
        return fail("err_short")
    return piece("brief", b=study.brief_check(f["slug"], issue, held))


@web.get("/accuracy")
def accuracy():
    p = DATA / "accuracy.json"
    return render_template("accuracy.html", r=json.loads(p.read_text(encoding="utf-8")) if p.exists() else None)


@web.get("/changes")
def changes():
    return render_template("changes.html", rows=sv.notices(store()))


@web.route("/removal", methods=["GET", "POST"])
def removal():
    if request.method == "POST":
        use("post")
        sv.ask_removal(store(), form())
        flash(L("Your request has reached us. We will look at it within 7 days.", "आपका अनुरोध मिल गया। हम 7 दिन में देखेंगे।", "آپ کی درخواست مل گئی۔ ہم 7 دن میں دیکھیں گے۔"), "success")
        return redirect(url_for("web.removal"))
    return render_template("removal.html", ref=sv.clean(request.args.get("ref"), 300))


@web.route("/feedback", methods=["GET", "POST"])
def feedback():
    if request.method == "POST":
        use("post")
        sv.add_feedback(store(), g.user["id"] if g.user else "", request.form.get("text"), request.form.get("page"))
        flash(L("Thank you. We read every message.", "धन्यवाद। हम हर संदेश पढ़ते हैं।", "شکریہ۔ ہم ہر پیغام پڑھتے ہیں۔"), "success")
        return redirect(url_for("web.feedback"))
    return render_template("feedback.html", page=sv.clean(request.args.get("page"), 120))


@web.get("/about")
def about():
    return render_template("about.html", sc=sc().status(), editions={a: v[2] for a, v in law.library().acts.items()}, credit=law.CREDIT_MAP)


@web.get("/developers")
def developers():
    return render_template("developers.html")


@web.get("/offline")
def offline():
    return render_template("error.html", code="", title=L("You are offline", "आप ऑफ़लाइन हैं", "آپ آف لائن ہیں"), text=L("Guides, rights, emergency help and court words that you opened before still work.", "पहले खोली गई गाइड, अधिकार, आपात मदद और अदालती शब्द अब भी चलेंगे।", "پہلے کھولی گئی گائیڈ، حقوق، ہنگامی مدد اور عدالتی الفاظ اب بھی چلیں گے۔"))


# ================================================================== accounts
@web.get("/login")
def login():
    return render_template("login.html") if not g.user else redirect(url_for("web.account"))


def _start(u: dict) -> None:
    session.clear()
    session.permanent = True
    session.update({"uid": u["id"], "csrf": secrets.token_urlsafe(24)})


@web.post("/auth/google")
def auth_google():
    if not config.firebase_service_account():
        return fail("err_login")
    use("login")
    body = request.get_json(silent=True) or {}
    try:
        info = verify_google_token(str(body.get("token", "")))
    except Exception:  # noqa: BLE001 - any bad token
        return fail("err_login", 401)
    _start(sv.sign_in(store(), info["uid"], info.get("name", ""), info.get("email", ""), bool(info.get("email_verified")), config.admin_emails()))
    return jsonify(ok=True, next=safe_next(body.get("next"), "/case-file"))


def verify_google_token(token: str) -> dict:
    """Checks a Firebase ID token (tests replace this)."""
    import firebase_admin
    from firebase_admin import auth, credentials

    try:
        firebase_admin.get_app()
    except ValueError:
        info = config.firebase_service_account()
        firebase_admin.initialize_app(credentials.Certificate(info), {"projectId": info.get("project_id")})
    return auth.verify_id_token(token, clock_skew_seconds=10)


@web.post("/auth/dev")
def auth_dev():
    if not config.dev_login():
        abort(404)
    admin = request.form.get("as") == "admin"
    email = next(iter(config.admin_emails())) if admin else "student@example.com"
    _start(sv.sign_in(store(), "dev-admin" if admin else "dev-student", "Test Admin" if admin else "Test Student", email, True, config.admin_emails()))
    return redirect("/admin" if admin else "/case-file")


@web.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("web.home"))



@web.get("/account")
@login_required
def account():
    return render_template("account.html")


@web.post("/account/<what>")
@login_required
def account_do(what: str):
    uid, st = g.user["id"], store()
    if what == "name":
        st.update("users", uid, name=sv.good_name(request.form.get("name")))
    elif what == "delete":
        sv.delete_account(st, uid)
        session.clear()
        return redirect(url_for("web.home"))
    else:
        abort(404)
    flash(L("Saved.", "सहेजा गया।", "محفوظ ہو گیا۔"), "success")
    return redirect(url_for("web.account"))


@web.get("/me/export.json")
@login_required
def me_export():
    return _file(json.dumps(sv.export(g.user), ensure_ascii=False, indent=2), "application/json", "NyayDost-my-data.json")


@web.get("/admin")
@admin_required
def admin():
    st = store()
    return render_template("admin.html", rows=sv.notices(st), removals=[r for r in st.all("removals") if r["state"] == "new"], notes=sorted(st.all("feedback"), key=lambda x: x["at"], reverse=True)[:50], users=st.count("users"), hidden=st.all("hidden"), sc=sc().status(), note=sc().note, ai=llm.configured())


@web.post("/admin/<what>")
@admin_required
def admin_do(what: str):
    st, f = store(), form()
    if what == "notice":
        sv.add_notice(st, f)
    elif what == "notice-delete":
        st.delete("notices", f.get("id", ""))
    elif what == "removal":
        sv.settle_removal(st, f.get("id", ""), f.get("hide") == "1")
    elif what == "unhide":
        st.delete("hidden", f.get("id", ""))
    elif what == "feedback-delete":
        st.delete("feedback", f.get("id", ""))
    else:
        abort(404)
    return redirect(url_for("web.admin"))


# ================================================================== PWA and small files
@web.get("/manifest.webmanifest")
def manifest():
    icon = [{"src": "/static/img/icon-192.png", "sizes": "192x192"}]
    body = {"name": f"{APP_NAME} by {COMPANY['name']}", "short_name": APP_NAME, "start_url": "/?source=pwa", "scope": "/", "display": "standalone", "background_color": "#F6F8FC", "theme_color": "#0F4784", "lang": "en-IN",
            "description": "Indian law in plain words: guides, documents, deadlines and judgments.", "categories": ["education", "utilities"],
            "icons": [{"src": "/static/img/icon-192.png", "sizes": "192x192", "type": "image/png"}, {"src": "/static/img/icon-512.png", "sizes": "512x512", "type": "image/png"}, {"src": "/static/img/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}],
            "shortcuts": [{"name": "Emergency", "url": "/emergency", "icons": icon}, {"name": "Ask", "url": "/ask", "icons": icon}, {"name": "My case file", "url": "/case-file", "icons": icon}]}
    return Response(json.dumps(body, ensure_ascii=False), mimetype="application/manifest+json")


OFFLINE_PAGES = ["/offline", "/emergency", "/rights", "/words", "/guides", "/case-file"]


@web.get("/sw.js")
def service_worker():
    body = (STATIC / "js" / "sw.js").read_text(encoding="utf-8").replace("__ASSET__", current_app.extensions["nd_asset"]).replace("__PAGES__", json.dumps(OFFLINE_PAGES))
    return Response(body, mimetype="application/javascript", headers={"Service-Worker-Allowed": "/", "Cache-Control": "no-cache"})


@web.get("/favicon.ico")
def favicon():
    return send_from_directory(STATIC / "img", "favicon.ico", mimetype="image/x-icon")


@web.get("/robots.txt")
def robots():
    """Judgment pages stay out of search engines, so that a person's old case does not follow their name around."""
    return Response(f"User-agent: *\nAllow: /\nDisallow: /api/\nDisallow: /admin\nDisallow: /me/\nDisallow: /judgment/\nDisallow: /judgments/\nDisallow: /account\nSitemap: {APP_URL}/sitemap.xml\n", mimetype="text/plain")


@web.get("/sitemap.xml")
def sitemap():
    pages = ["/", "/start", "/ask", "/guides", "/rights", "/emergency", "/words", "/free-lawyer", "/documents", "/read", "/compare", "/check-notice", "/law", "/old-new", "/judgments", "/landmarks", "/calculators", "/case-file", "/study", "/accuracy", "/changes", "/about", "/developers"]
    pages += [f"/guides/{k}" for k in GUIDES] + [f"/documents/{k}" for k in docs.DOCS] + [f"/landmarks/{c['slug']}" for c in landmarks.CASES] + [f"/law/{a}" for a in law.NAMES]
    return Response('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{APP_URL}{u}</loc></url>" for u in pages) + "</urlset>", mimetype="application/xml")


@web.get("/healthz")
def healthz():
    s = sc().status()
    return jsonify(ok=True, app=APP_NAME, version=APP_VERSION, storage=store().kind, judgments=s["count"], judgment_years=s["years"])


# ================================================================== JSON API
def _body() -> dict:
    d = request.get_json(silent=True)
    return d if isinstance(d, dict) else {}


LANG_WORDS = {"english": "en", "hindi": "hi", "urdu": "ur", "en": "en", "hi": "hi", "ur": "ur", "हिन्दी": "hi", "اردو": "ur"}


@api.post("/get-response")
def api_get_response():
    """The first version's address: {message, country, language, location} -> {reply}. Still works."""
    use("ask")
    d = _body()
    q = sv.clean(d.get("message"), 1500)
    if not q:
        return jsonify(error="No message provided"), 400
    lg = LANG_WORDS.get(str(d.get("language", "")).strip().lower(), "en")
    country = sv.clean(d.get("country"), 40) or "India"
    a = ask.answer(q, lg, country, sv.clean(d.get("location"), 80), ai_ok(), cloud)
    return jsonify(reply=ask.plain_answer(a, lg), provider=a.provider)


@api.post("/draft-document")
def api_draft_document():
    """The first version's address: {doc_type, country, details} -> {draft}. Still works."""
    use("ask")
    d = _body()
    kind, details = sv.clean(d.get("doc_type"), 120), sv.clean(d.get("details"), 4000)
    if not kind or not details:
        return jsonify(error="Document type or details missing"), 400
    lg = LANG_WORDS.get(str(d.get("language", "")).strip().lower(), "en")
    r = ask.draft(kind, details, sv.clean(d.get("country"), 40) or "India", lg, cloud) if ai_ok() else None
    if not r:
        return jsonify(error=f"No AI service answered. Ready-made documents: {APP_URL}/documents"), 503
    return jsonify(draft="**This is an AI draft. A lawyer should check it before use.**\n\n" + r.text.strip(), provider=r.provider)


def _sec(s: dict, full: bool = False) -> dict:
    out = {"act": s["act"], "act_name": law.NAMES[s["act"]][0], "number": s["no"], "title": s["title"], "url": f"{APP_URL}/law/{s['act']}/{s['no']}"}
    return out | ({"text": s["text"], "edition": law.library().acts[s["act"]][2]} if full else {})


@api.get("/v1/search")
def api_search():
    use("api")
    q = sv.clean(request.args.get("q"), 200)
    gs, secs = ask.find(q) if q else ([], [])
    return jsonify(ok=True, guides=[{"key": x["key"], "title": x["title"][0], "url": f"{APP_URL}/guides/{x['key']}"} for x in gs], sections=[_sec(s) for s in secs])


@api.get("/v1/section/<act>/<no>")
def api_section(act: str, no: str):
    use("api")
    s = law.library().get(act, no)
    return jsonify(ok=True, **_sec(s, True)) if s else (jsonify(ok=False, error="No such section"), 404)


@api.get("/v1/convert/<code>/<no>")
def api_convert(code: str, no: str):
    use("api")
    if code.upper() not in ("IPC", "CRPC", "IEA"):
        return jsonify(ok=False, error="code must be IPC, CRPC or IEA"), 400
    return jsonify(ok=True, rows=law.library().convert(code.upper(), no), source=f"{law.CREDIT_MAP[0]} (CC BY 4.0), {law.CREDIT_MAP[1]}")


@api.get("/v1/guides")
def api_guides():
    use("api")
    return jsonify(ok=True, checked=CHECKED, guides=[{"key": k, "area": x["area"], "title": x["title"][0]} for k, x in GUIDES.items()])


@api.get("/v1/guides/<key>")
def api_guide(key: str):
    use("api")
    x = GUIDES.get(key)
    if not x:
        return jsonify(ok=False, error="No such guide"), 404
    lg = pick(request.args.get("lang"), LANGS, "en")
    return jsonify(ok=True, key=key, checked=CHECKED, title=tr(x["title"], lg), summary=tr(x["short"], lg), steps=[tr(s, lg) for s in x["steps"]], time_limit=tr(x["deadline"], lg), where=tr(x["office"], lg), papers=[tr(p, lg) for p in x["papers"]], sections=[f"{a} {n}" for a, n in x["sections"]], other_law=[n for n, _ in x["other"]], note="General information, not legal advice. Free lawyer: 15100.")


@api.get("/v1/judgments")
def api_judgments():
    use("judg")
    a = {k: sv.clean(request.args.get(k), 80) for k in ("q", "year", "judge")}
    r = sc().search(a["q"], a["year"], a["judge"], "", page_no(), sv.hidden_refs(store()))
    return jsonify(ok=True, court="Supreme Court of India", total=r["total"], page=r["page"], judgments=[judgments.api_row(x) for x in r["rows"]], source="Dattam Labs, Indian Supreme Court Judgments, CC BY 4.0", note="Names of private people cannot be searched.")


@api.route("/<path:_x>", methods=["OPTIONS"])
def api_options(_x: str):
    return Response(status=204)
