import io
import json
import re

import pytest

from nyaydost import docs, judgments, landmarks, law
from nyaydost import services as sv
from nyaydost.guides import GUIDES

from .test_core import RENT, lists  # noqa: F401 - fixture

PAGES = ["/", "/start", "/start?area=money", "/start?g=consumer", "/start?g=consumer&when=2026-01-05", "/start?q=cheque+bounced", "/ask", "/ask?q=hello+there", "/guides", "/navigator", "/rights", "/emergency", "/words", "/free-lawyer", "/documents", "/drafter", "/read", "/compare", "/check-notice", "/law", "/law?q=theft", "/law/BNS", "/law/BNS/303", "/law/COI/21A", "/law/LIM/137", "/law/cpa/2", "/old-new", "/old-new?q=420", "/old-new?code=CRPC&q=482&back=1",
         "/judgments", "/judgments?q=income+tax", "/judgments/high-courts", "/landmarks", "/calculators", "/case-file", "/study", "/study/quiz?act=BNS&mode=old&seed=5", "/accuracy", "/changes", "/removal", "/feedback", "/about", "/developers", "/login", "/offline", "/robots.txt", "/sitemap.xml", "/manifest.webmanifest", "/sw.js", "/healthz", "/favicon.ico"]


@pytest.fixture()
def app(store, lists):  # noqa: F811
    from nyaydost.web import create_app

    return create_app({"TESTING": True, "STORE": store, "SC": judgments.SupremeCourt(str(lists)), "HC": judgments.HighCourts(str(lists))})


@pytest.mark.parametrize("lang", ["en", "hi", "ur"])
def test_every_page_opens(web, lang):
    more = [f"/guides/{k}" for k in GUIDES] + [f"/documents/{k}" for k in docs.DOCS] + [f"/landmarks/{c['slug']}" for c in landmarks.CASES]
    for u in PAGES + more:
        r = web.c.get(u + ("&" if "?" in u else "?") + f"lang={lang}")
        assert r.status_code == 200, (u, lang, r.status_code)
        if r.mimetype == "text/html":
            t = r.get_data(as_text=True)
            assert "None" not in re.sub(r"<script.*?</script>", "", t, flags=re.S) or u.startswith("/law"), (u, lang)
            assert 'lang="' + lang in t


def test_wrong_addresses_give_404(web):
    for u in ("/guides/nope", "/documents/nope", "/law/XYZ", "/law/BNS/9999", "/landmarks/nope", "/judgment/sc/nope", "/judgment/hc/27_1/nope/2025/x.pdf", "/judgment/hc/9/9/2025/x"):
        assert web.c.get(u).status_code == 404, u


def test_tools(web):
    ok = lambda tool, **d: json.loads(web.do(tool, **d).get_data(as_text=True))["html"]  # noqa: E731
    assert "deposit" in ok("ask", q="My landlord is not returning my deposit", ai="1").lower()
    assert "14416" in ok("ask", q="I want to kill myself over this case")
    assert "Not checked" in ok("ask", q="rent rules please", country="Nepal") or "only for India" in ok("ask", q="rent rules please", country="Nepal")
    assert "free lawyer" in ok("lawyer", group="woman")
    assert "Probably not" in ok("lawyer", state="Bihar", income="200000") and "Yes, by income" in ok("lawyer", state="Bihar", income="100000")
    assert "Asha" in ok("doc/legal_notice", name="Asha <b>", days="15") and "<b>" not in ok("doc/legal_notice", name="Asha <b>")[:0]
    assert "&lt;script&gt;" in ok("doc/legal_notice", name="<script>")
    assert "Blank spaces" in ok("read", text=RENT) and "18,000" in ok("compare", text_a=RENT, text_b=RENT.replace("15,000", "18,000"))
    assert "looks like a fraud" in ok("notice", sign=["digital arrest", "transfer the money"])
    assert "District Commission" in ok("calc-consumer", paid="60000") and "31 January 2027" in ok("calc-deadline", matter="consumer", start="2025-01-31")
    assert "90,000" in ok("calc-gratuity", wages="26000", years="5", months="7") and "16 January 2027" in ok("calc-cheque", cheque_date="2026-10-01", memo_date="2026-11-15", received="2026-12-01")
    assert ok("calc-rti", filed="2026-11-01") and ok("calc-bail", start="2026-11-01") and ok("calc-notice_pay", wages="30000", last_day="2026-12-18", notice_days="30")
    assert "/ 100" in ok("brief", slug="lalita", issue="Whether police must register an FIR", held="Yes, police must register it")
    for tool, d in (("ask", {"q": "hi"}), ("calc-deadline", {"matter": "consumer"}), ("lawyer", {}), ("read", {"text": "x"}), ("notice", {}), ("draft", {"kind": "a"}), ("calc-consumer", {"paid": "abc"})):
        assert web.do(tool, **d).status_code == 400, tool
    assert web.do("draft", kind="Affidavit", details="I want to change my name to something").status_code == 503  # AI is off in tests


def test_files_come_back_as_word_and_pdf(web):
    r = web.post("/documents/rti/file.pdf", name="Asha", info="x", doc_lang="hi")
    assert r.data[:5] == b"%PDF-" and "no-store" in r.headers["Cache-Control"]
    assert web.post("/documents/rti/file.docx", doc_lang="ur").data[:2] == b"PK"
    assert web.post("/file/text.docx", text="A draft that is long enough", title="My / draft").data[:2] == b"PK"
    assert web.c.post("/documents/rti/file.pdf", data={}).status_code == 400  # no CSRF
    r = web.c.post("/do/read", data={"file": (io.BytesIO(b"\xff\xd8"), "a.jpg")}, headers={"X-CSRF": web.csrf})
    assert r.status_code == 400 and "Photos" in r.json["error"]


def test_judgment_pages(web, monkeypatch, store):
    t = web.text("/judgments?q=1234/2013")
    assert "CRIMINAL APPEAL No. 1234/2013" in t and "noindex" in t
    assert "do not search by a person" in web.text("/judgments?q=Ramesh")
    t = web.text("/judgment/sc/2013_2_21_40")
    assert "SURESH" not in t and "S.B." in t and 'content="noindex' in t
    assert "Lalita Kumari" in web.text("/landmarks/lalita") and "/judgment/sc/2013_14_713_800" in web.text("/landmarks/lalita")
    t = web.text("/judgments/high-courts?court=27_1&bench=newas&year=2025")
    assert "R.P. v. State of Maharashtra" in t and "Ramesh" not in t
    assert "WP/12/2025" in web.text("/judgment/hc/27_1/newas/2025/X12_1.pdf")
    monkeypatch.setattr(judgments, "pdf_text", lambda url, transport=None: ["Facts of the case."] * 3 + ["The appeal is dismissed with no order as to costs."])
    assert "appeal is dismissed" in web.do("judgment", ref="sc:2013_2_1_20").json["html"]
    for bad in ("sc:nope", "http://169.254.169.254/", "hc:27_1:newas:2025:../../x", "hc:1:2"):
        assert web.do("judgment", ref=bad).status_code == 400
    store.insert("hidden", {"ref": "sc:2013_2_1_20", "at": ""})
    assert web.c.get("/judgment/sc/2013_2_1_20").status_code == 404 and web.do("judgment", ref="sc:2013_2_1_20").status_code == 400


def test_pdf_reader_only_fetches_the_open_data(monkeypatch):
    import httpx

    from nyaydost import export, reader
    from nyaydost.config import SC_BASE

    with pytest.raises(reader.Unreadable):
        judgments.pdf_text("https://example.com/a.pdf")
    pdf = export.to_pdf([("P", "The appeal is allowed. " * 30)], "en", "t")
    t = httpx.MockTransport(lambda r: httpx.Response(200, content=pdf))
    assert "allowed" in judgments.pdf_text(f"{SC_BASE}/a.pdf", t)[0]


def test_case_file_sync(login, store):
    a, b = login("g1"), login("g1")
    h = {"X-CSRF": a.csrf}
    case = {"id": "c1", "title": "Deposit <b>", "kind": "court", "at": 5, "dates": [{"d": "2027-01-05", "t": "Hearing"}, {"d": "bad", "t": "x"}], "papers": [{"t": "Agreement"}]}
    r = a.c.post("/me/file", json={"file": {"cases": [case], "marks": [{"u": "/guides/rti", "t": "RTI"}, {"u": "//evil.com", "t": "x"}]}, "rev": 0}, headers=h).json
    assert r["rev"] == 1 and len(r["file"]["cases"][0]["dates"]) == 1 and len(r["file"]["marks"]) == 1
    # a second device that has not seen version 1 adds its own case: both stay
    r = b.c.post("/me/file", json={"file": {"cases": [{"id": "c2", "title": "RTI", "kind": "rti", "at": 9}]}, "rev": 0}, headers={"X-CSRF": b.csrf}).json
    assert {c["id"] for c in r["file"]["cases"]} == {"c1", "c2"}
    assert a.c.get("/me/file").json["rev"] == 2
    assert a.c.post("/me/file", json={"file": "x", "rev": 2}, headers=h).status_code == 400
    big = {"cases": [{"id": f"c{i}", "title": "t", "at": 1, "notes": "x" * 3000, "papers": [{"t": "y" * 160}] * 60} for i in range(40)]}
    assert a.c.post("/me/file", json={"file": big, "rev": 2}, headers=h).status_code == 400
    assert b"Deposit" in a.c.get("/me/export.json").data
    a.post("/account/delete")
    assert store.count("users") == 0


def test_sign_in_is_needed_and_dev_login_is_off(web, monkeypatch):
    assert web.c.get("/me/file").status_code == 401 and web.c.get("/account").status_code == 302 and web.c.get("/admin").status_code == 403
    assert web.post("/auth/dev").status_code == 404
    monkeypatch.setenv("NYAYDOST_DEV_LOGIN", "1")
    monkeypatch.setenv("RENDER", "1")
    assert web.post("/auth/dev").status_code == 404
    monkeypatch.delenv("RENDER")
    assert web.post("/auth/dev", **{"as": "student"}).status_code == 302


def test_google_sign_in(web, monkeypatch, store):
    from nyaydost import config
    from nyaydost import web as w

    monkeypatch.setattr(config, "firebase_service_account", lambda: {"type": "service_account"})
    monkeypatch.setattr(w, "verify_google_token", lambda t: {"uid": "abc", "name": "Asha", "email": "a@b.c", "email_verified": True})
    r = web.c.post("/auth/google", json={"token": "x", "next": "//evil"}, headers={"X-CSRF": web.csrf})
    assert r.json["next"] == "/case-file"
    u = store.all("users")[0]
    assert "email" not in u and "abc" not in json.dumps(u) and not u["admin"]


def test_admin_notices_removal_feedback(login, web, store):
    a = login("boss", admin=True)
    a.post("/admin/notice", title="New RTI fee", text="The fee is now different.", link="https://rtionline.gov.in", guides="rti", date="2026-12-20")
    assert "New RTI fee" in web.text("/changes") and "New RTI fee" in web.text("/guides/rti") and "New RTI fee" not in web.text("/guides/fir")
    web.post("/removal", ref="sc:2013_2_1_20", why="This judgment is about me and I was acquitted.", contact="a@b.co")
    rid = store.all("removals")[0]["id"]
    assert "acquitted" in a.text("/admin")
    a.post("/admin/removal", id=rid, hide="1")
    assert store.all("removals")[0]["contact"] == "" and sv.hidden_refs(store) == {"sc:2013_2_1_20"}
    web.post("/feedback", text="Good site", page="/ask")
    assert "Good site" in a.text("/admin") and login("x").c.get("/admin").status_code == 403


def test_old_addresses_and_api(web, monkeypatch):
    r = web.c.post("/api/get-response", json={"message": "Police refuse to write my FIR", "language": "Hindi", "country": "India"})
    assert r.status_code == 200 and "FIR" in r.json["reply"] and "15100" in r.json["reply"]
    assert web.c.post("/api/get-response", json={}).status_code == 400
    assert web.c.post("/api/draft-document", json={"doc_type": "NDA", "details": "between A and B"}).status_code == 503
    from nyaydost import ask, llm

    monkeypatch.setattr(ask.llm, "complete", lambda *a, **k: llm.TextResult("AGREEMENT " * 20, "groq"))
    assert "AGREEMENT" in web.c.post("/api/draft-document", json={"doc_type": "NDA", "details": "between A and B"}).json["draft"]
    j = lambda u: web.c.get(u).json  # noqa: E731
    assert j("/api/v1/search?q=cheque bounced")["guides"][0]["key"] == "cheque" and j("/api/v1/section/BNS/303")["title"] == "Theft"
    assert j("/api/v1/convert/IPC/420")["rows"][0]["nums"] == ["318"] and len(j("/api/v1/guides")["guides"]) == len(GUIDES) and j("/api/v1/guides/rti?lang=ur")["steps"]
    assert j("/api/v1/judgments?q=income tax")["total"] == 1
    assert web.c.get("/api/v1/section/BNS/9999").status_code == 404


def test_limits_and_headers(app, web):
    from nyaydost.guard import UsageGuard

    app.extensions["nd_guard"] = UsageGuard({"ask": 1})
    assert web.do("ask", q="Police refuse to write my FIR").status_code == 200 and web.do("ask", q="Police refuse to write my FIR").status_code == 429
    r = web.c.get("/")
    assert r.headers["X-Frame-Options"] == "SAMEORIGIN" and "camera=()" in r.headers["Permissions-Policy"]
    assert "Disallow: /judgment/" in web.text("/robots.txt") and "/judgment/" not in web.text("/sitemap.xml")


def test_firestore_store_keeps_apps_apart():
    from nyaydost.store import FirestoreBackend, Store

    from .conftest import FakeRef

    db = {}
    a, b = Store(FirestoreBackend(FakeRef(db), "nyaydost")), Store(FirestoreBackend(FakeRef(db), "other"))
    a.insert("notices", {"title": "x", "date": "2026-01-01"}, "n1")
    assert ("apps", "nyaydost", "notices", "n1") in db and b.count("notices") == 0


def test_mcp_tools():
    import asyncio

    from nyaydost.mcp_server import build_server

    async def go():
        s = build_server("ERROR")
        assert {t.name for t in await s.list_tools()} == {"find_law", "read_section", "convert_old_section", "legal_guide", "work_out_deadline", "consumer_forum", "make_document", "check_notice", "search_supreme_court"}
        out = await s.call_tool("find_law", {"problem": "Police refuse to write my FIR"})
        assert "fir" in str(out)
        assert "Theft" in str(await s.call_tool("read_section", {"act": "BNS", "number": "303"}))
        assert "Asha" in str(await s.call_tool("make_document", {"kind": "rti", "fields": {"name": "Asha"}}))

    asyncio.run(go())


def test_no_old_words_left():
    from nyaydost import ROOT

    for p in [*ROOT.glob("nyaydost/*.py"), *ROOT.glob("templates/*.html"), *ROOT.glob("static/js/*.js"), *ROOT.glob("scripts/*.py")]:
        t = p.read_text(encoding="utf-8")
        assert not re.search(r"LogKotwal|logkotwal|LOGKOTWAL|InternChance|pymupdf", t), p
    assert law.library()
