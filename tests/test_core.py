import json
import sqlite3
from datetime import date

import pytest

from nyaydost import DATA, ask, calc, docs, export, jindex, judgments, landmarks, law, reader, rights, study
from nyaydost.guides import AREAS, GUIDES
from nyaydost.redact import redact

ARAB = lambda s: any("\u0600" <= c <= "\u06ff" for c in s)  # noqa: E731
DEVA = lambda s: any("\u0900" <= c <= "\u097f" for c in s)  # noqa: E731


def three(x, where):
    assert len(x) == 3, where
    assert x[0] and DEVA(x[1]) and ARAB(x[2]), (where, x)


def test_law_library_is_complete():
    lib = law.library()
    assert {a: len(v) for a, v in lib.order.items()} == {"BNS": 358, "BNSS": 531, "BSA": 170, "CPA": 107, "COI": 471, "LIM": 137}
    assert lib.get("BNS", "303")["title"] == "Theft" and "dishonestly" in lib.get("BNS", "303")["text"]
    assert "twenty-four hours" in lib.get("BNSS", "58")["text"]
    # the India Code file repeats section 59 under 58 and leaves out parts of 33, 215 and 219: ours follow the Gazette
    assert "burden of proving" in lib.get("BNSS", "33")["text"] and "(4) For the purposes" in lib.get("BNSS", "215")["text"] and "(7) The provisions" in lib.get("BNSS", "219")["text"]
    assert not any("vide notification" in s["text"].lower() for s in lib.sec.values())
    for s in lib.sec.values():
        assert s["text"].strip() and s["title"].strip()
        for n in law.notes(s):
            three(n, s["no"])


def test_guides_are_whole_in_three_languages():
    lib = law.library()
    for k, g in GUIDES.items():
        assert g["area"] in AREAS and g["steps"] and g["papers"]
        for x in (g["title"], g["short"], g["deadline"], g["office"], *g["steps"], *g["papers"]):
            three(x, k)
        assert all(lib.get(*s) for s in g["sections"]), k
        assert all(d in docs.DOCS for d in g["docs"]), k
    for x in [*rights.HELPLINES, *rights.AID_GROUPS, *rights.WORDS]:
        three(x[1], x[0])
    for c in landmarks.CASES:
        three(c["text"], c["slug"])
        assert all(lib.get(*s) for s in c["law"]) and all(f in c["name"].lower() for f in c["find"]), c["slug"]


def test_old_to_new_sections():
    lib = law.library()
    assert lib.convert("IPC", "420")[0]["nums"] == ["318"]
    assert lib.convert("IPC", "302")[0]["nums"] == ["103"]
    assert lib.convert("CRPC", "438")[0]["nums"] == ["482"]
    assert any(r["old"] == "IPC 379" for r in lib.convert("IPC", "303", True))
    assert "IPC 420" in lib.olds("BNS", "318")
    assert lib.by_number("IPC 420")[0]["no"] == "318" and lib.by_number("Article 21")[0]["act"] == "COI"


def test_accuracy_page_matches_the_code():
    import sys

    sys.path.insert(0, str(DATA.parent / "scripts"))
    import run_accuracy

    saved = json.loads((DATA / "accuracy.json").read_text(encoding="utf-8"))
    for k, name in (("old", "accuracy_questions.json"), ("new", "accuracy_new.json")):
        now = run_accuracy.run(name)
        assert {x: now[x] for x in ("n", "top3", "top7", "guide")} == {x: saved[k][x] for x in ("n", "top3", "top7", "guide")}


def test_answers_without_ai_and_in_a_crisis():
    a = ask.answer("My landlord is not returning my deposit")
    assert a.provider == "rules" and a.guides[0]["key"] == "deposit" and a.sections
    assert ask.answer("I want to die because of this loan").crisis
    assert ask.answer("मैं मरना चाहता हूँ").crisis
    assert "15100" in ask.plain_answer(a, "en")
    x = ask.answer("How do I rent a house?", country="Nepal")
    assert not x.text and not x.guides and x.country == "Nepal"


def test_ai_answer_flags_laws_outside_its_sources(monkeypatch):
    from nyaydost import llm

    seen = {}

    def fake(system, user, accept, *a, **k):
        seen["user"], seen["system"] = user, system
        t = "Go to the police and ask for an FIR under section 173 BNSS. You can also use section 999 BNS and section 66D of the IT Act. " * 2
        assert accept(t)
        return llm.TextResult(t, "groq")

    monkeypatch.setattr(llm, "complete", fake)
    a = ask.answer("Police refuse to register my FIR, I am Rahul Sharma, 9876543210")
    assert a.provider == "groq"
    assert any("999" in x for x in a.unchecked) and any("66D" in x for x in a.unchecked) and not any("173" in x for x in a.unchecked)
    assert "9876543210" not in seen["user"] and "Rahul" not in seen["user"] and "INSTRUCTIONS" not in seen["user"].upper()


def test_understanding_step_only_for_unknown_wording(monkeypatch):
    from nyaydost import llm

    calls = []

    def fake(system, user, accept, *a, **k):
        calls.append(system[:20])
        return llm.TextResult("GUIDE: consumer\nWORDS: consumer complaint defect goods", "groq") if system.startswith("Sort a question") else None

    monkeypatch.setattr(llm, "complete", fake)
    a = ask.answer("The thing I got is not like the picture")
    assert a.guides[0]["key"] == "consumer" and len(calls) == 2
    calls.clear()
    ask.answer("Police refuse to register my FIR")
    assert len(calls) == 1


def test_personal_details_are_hidden():
    t, n = redact("I am Rahul Sharma s/o Mr. Mohan Lal, 98765 43210, r@x.com, PAN ABCDE1234F, 1234 5678 9012. Rahul paid Rs 12,00,000 on 12-03-2025. MH 12 AB 1234. Case 123/2024, section 318(4).")
    for bad in ("Rahul", "Sharma", "Mohan", "43210", "r@x", "ABCDE1234F", "5678", "AB 1234"):
        assert bad not in t, (bad, t)
    for good in ("12,00,000", "12-03-2025", "123/2024", "318(4)"):
        assert good in t
    assert redact("ABC Traders sold it", ["ABC Traders"])[0].startswith("[NAME]")
    assert "[NAME]" in redact("मेरा नाम आशा वर्मा है")[0] and "[NAME]" in redact("میرا نام عائشہ خان ہے")[0]


def test_documents_in_three_languages():
    for k, d in docs.DOCS.items():
        three(d["title"], k)
        for lg in ("en", "hi", "ur"):
            lines = docs.build(k, {}, lg, date(2026, 12, 23))
            assert docs.BLANK in docs.plain(lines) and "{" not in docs.plain(lines), (k, lg)
            assert export.to_pdf(lines, lg, k)[:5] == b"%PDF-" and export.to_docx(lines, lg, k)[:2] == b"PK"
    t = docs.plain(docs.build("legal_notice", {"name": "Asha", "facts": "A\nB", "days": "15", "demand": "Pay"}, "en"))
    assert "within 15 days" in t and "Asha" in t
    no_reply = docs.plain(docs.build("rti_appeal", {"rti_date": "2026-01-05", "facts": "No reply"}, "en"))
    assert "05-01-2026" in no_reply and "replied on" not in no_reply
    assert docs.money("12345678") == "1,23,45,678"


def test_calculators():
    t = date(2026, 12, 23)
    r = calc.deadline("consumer", "2025-01-31", t)
    assert r["end"] == date(2027, 1, 31) and r["left"] == 39
    assert calc.add_months(date(2024, 8, 31), 6) == date(2025, 2, 28)
    assert calc.consumer(5_000_000)["level"] == "district" and calc.consumer(5_000_001)["level"] == "state" and calc.consumer(20_000_001)["level"] == "national" and calc.consumer(400000)["fee"] == 0
    g = calc.gratuity(26000, 5, 7, False)
    assert g["amount"] == 90000 and calc.gratuity(26000, 5, 6, False)["amount"] == 75000 and not calc.gratuity(26000, 4, 11, False)["eligible"] and calc.gratuity(26000, 1, 0, True)["eligible"]
    c = calc.cheque("2026-10-01", "2026-11-15", "2026-12-01")
    assert c["notice_by"] == date(2026, 12, 15) and c["pay_by"] == date(2026, 12, 16) and c["file_by"] == date(2027, 1, 16)
    assert calc.rti("2026-11-01", False, False, None, t)["due"] == date(2026, 12, 1) and calc.rti("2026-11-01", True, False, None, t)["due"] == date(2026, 11, 3)
    assert calc.bail("2026-11-01", False, t)["from"] == date(2026, 12, 31)
    assert calc.next_working(date(2026, 12, 18), 2) == date(2026, 12, 21)
    for bad in (lambda: calc.deadline("consumer", "x", t), lambda: calc.consumer("-5"), lambda: calc.consumer("nan"), lambda: calc.cheque("2026-05-01", "2026-04-01", None), lambda: calc.deadline("nope", "2026-01-01", t)):
        with pytest.raises(calc.BadInput):
            bad()


RENT = """RENT AGREEMENT
This agreement is made on 12/01/2026 between Mr. A Sharma and B.

1. The monthly rent is Rs. 15,000/- payable by the 5th.
2. The deposit of Rs 50,000 shall be forfeited if the tenant leaves within the lock-in period of 11 months.
3. The landlord may terminate at any time without assigning any reason.
4. Date: ________"""


def test_reading_and_comparing_papers():
    e = reader.explain(RENT)
    assert e["kind"] == "rent" and "12/01/2026" in e["dates"] and any("15,000" in m for m in e["money"])
    assert {"blank", "sole", "forfeit", "lockin"} <= {r["key"] for r in e["risks"]}
    c = reader.compare(RENT, RENT.replace("15,000", "18,000") + "\n5. Disputes go to arbitration in Chennai.")
    assert len(c["changed"]) == 1 and len(c["added"]) == 1 and [r["key"] for r in c["new_risks"]] == ["arbitration"]
    assert reader.compare(RENT, RENT)["changed"] == []
    for r in reader.RISKS:
        three(r[3], r[0])
        three(r[4], r[0])


def test_reading_files():
    pdf = export.to_pdf([("P", x) for x in RENT.split("\n")], "en", "t")
    assert "forfeited" in reader.read("a.pdf", pdf)
    assert "forfeited" in reader.read("a.docx", export.to_docx([("P", x) for x in RENT.split("\n")], "en", "t"))
    for name, raw, key in (("a.jpg", b"\xff\xd8xx", "err_photo"), ("a.exe", b"MZ", "err_type"), ("a.pdf", b"%PDF-1.4 broken", "err_file"), ("a.docx", b"PK broken", "err_file"), ("a.txt", b"x", "err_scan"), ("a.txt", b"x" * (reader.MAX_BYTES + 1), "err_big")):
        with pytest.raises(reader.Unreadable) as ex:
            reader.read(name, raw)
        assert ex.value.key == key


def test_notice_check():
    assert reader.check_notice("You are under digital arrest. Stay on the video call and transfer the money to RBI safe account in 2 hours.")["level"] == "fraud"
    assert reader.check_notice("Send ₹5000 by UPI to close the case, do not tell anyone")["level"] == "fraud"
    ok = reader.check_notice("In the court of the CJM, Panvel. Case No. 123/2026. CNR MHRG010012342026. Appear on 5 January 2027. By registered post.")
    assert ok["level"] == "unknown" and ok["good"]


def test_quiz_answers_are_right():
    lib = law.library()
    for act in study.QUIZ_ACTS:
        for mode in study.MODES:
            for q in study.quiz(act, mode, 10, 7):
                assert len(set(q["opts"])) == 4 and lib.get(*q["ref"])
                if q["ask"] == "which":
                    assert q["opts"][q["a"]].endswith(" " + q["ref"][1])
                if q["ask"] == "what":
                    assert q["opts"][q["a"]] == lib.get(*q["ref"])["title"]
                if q["ask"] == "new":
                    assert q["opts"][q["a"]] == " ".join(q["ref"])
    assert study.brief_check("lalita", "Whether police must register an FIR?", "Police must register an FIR for a cognizable offence; an inquiry is allowed only in some cases")["score"] > 60


# ------------------------------------------------------------------ judgments
def raw(title, no, day, extra=""):
    return f'<button id="link_0"><strong>{title}</strong></button><strong class="caseDetailsTD"><span>Decision Date :</span><font> {day}</font> | <span>Case No :</span><font> {no}</font> | <span>Disposal Nature :</span><font> Dismissed</font> | <span>Bench :</span><font> 2 Judges</font></strong>{extra}'


SC_ROWS = [("LALITA KUMARI versus GOVT. OF U.P. AND ORS.", "WRIT PETITION (CRIMINAL) No. 68/2008", "12-11-2013", "2013_14_713_800", "[2013] 14 S.C.R. 713", "2013INSC748", ""), ("RAMESH KUMAR versus STATE OF PUNJAB", "CRIMINAL APPEAL No. 1234/2013", "01-03-2013", "2013_2_1_20", "[2013] 2 S.C.R. 1", "2013INSC100", ""),
           ("SURESH BABU versus STATE OF KERALA", "CRIMINAL APPEAL No. 55/2013", "05-03-2013", "2013_2_21_40", "[2013] 2 S.C.R. 21", "2013INSC101", "offence of rape of a minor girl"), ("COMMISSIONER OF INCOME TAX versus TATA STEEL LTD.", "CIVIL APPEAL No. 777/2012", "09-04-2013", "2013_3_1_9", "[2013] 3 S.C.R. 1", "", "")]


@pytest.fixture(scope="session")
def lists(tmp_path_factory):
    import pyarrow as pa
    import pyarrow.parquet as pq

    d = tmp_path_factory.mktemp("lists")
    rows = [{"title": t, "description": "", "judge": "P. SATHASIVAM, RANJAN GOGOI", "citation": c, "case_id": "", "cnr": "", "decision_date": day, "disposal_nature": "Dismissed", "available_languages": "ENG", "raw_html": raw(t, no, day, x), "path": p, "nc_display": nc} for t, no, day, p, c, nc, x in SC_ROWS]
    pq.write_table(pa.Table.from_pylist(rows), d / "sc.parquet")
    hc = [{"title": f"WP/{i}/2025 of Ramesh Patil Vs {'State of Maharashtra' if i % 2 else 'Sunita Patil'}", "judge": "HONOURABLE JUSTICE G.S. PATEL", "pdf_link": f"court/orders/X{i}_1.pdf#page", "cnr": f"HCBM{i:012d}", "decision_date": f"2025-{1 + i % 12:02d}-10", "disposal_nature": "DISPOSED"} for i in range(1, 61)]
    pq.write_table(pa.Table.from_pylist(hc), d / "hc.parquet")
    folder = d / "cache"
    folder.mkdir()
    jindex.load_sc(str(folder / "sc.db"), 2013, str(d / "sc.parquet"))
    jindex.load_hc(str(folder / "hc-27_1-newas-2025.db"), str(d / "hc.parquet"))
    return folder


def test_supreme_court_search(lists):
    sc = judgments.SupremeCourt(str(lists))
    one = lambda **k: [r["id"] for r in sc.search(**k)["rows"]]  # noqa: E731
    assert one(q="1234/2013") == ["2013_2_1_20"] and one(q="2013 INSC 0100") == ["2013_2_1_20"] and one(q="[2013] 14 S.C.R. 713") == ["2013_14_713_800"]
    assert one(q="income tax") == ["2013_3_1_9"] and len(one(judge="Justice Gogoi")) == 4 and len(one(year="2013")) == 4 and one(result="allowed") == []
    assert len(one(q="", year="2013", hidden={"sc:2013_2_1_20"})) == 3
    r = sc.search(q="Ramesh Kumar")
    assert r["total"] == 0 and r["person"]
    assert sc.landmark("lalita")[0]["pdf"].endswith("/data/pdf/year=2013/english/2013_14_713_800_EN.pdf")
    assert sc.status()["count"] == 4 and sc.status()["latest"] == "2013-11-12"
    assert sc.search(q='" OR 1=1 --')["total"] == 0


def test_private_names_never_enter_the_index(lists):
    con = sqlite3.connect(lists / "sc.db")
    org = " ".join(r[0] for r in con.execute("SELECT org FROM f"))
    assert "RAMESH" not in org.upper() and "LALITA" not in org.upper() and "TATA STEEL" in org.upper()
    assert con.execute("SELECT title, hide FROM j WHERE id = '2013_2_21_40'").fetchone() == ("S.B. v. State of Kerala", 1)
    con = sqlite3.connect(lists / "hc-27_1-newas-2025.db")
    assert "Ramesh" not in " ".join(r[0] + r[1] for r in con.execute("SELECT title, org FROM h"))


def test_capitals_from_the_court_list():
    assert jindex.title_case("P. SATHASIVAM, RANJAN GOGOI") == "P. Sathasivam, Ranjan Gogoi"
    assert jindex.title_case("CBI versus STATE OF U.P. AND ORS.") == "CBI v. State of U.P. and Ors."


def test_high_court_list(lists):
    hc = judgments.HighCourts(str(lists))
    assert hc.state("27_1", "newas", 2025) == "ready" and hc.open("27_1", "newas", 1999) == "new"  # offline in tests
    r = hc.search("27_1", "newas", 2025, q="WP 12")
    assert [x["caseno"] for x in r["rows"]] == ["WP/12/2025"] and r["rows"][0]["file"] == "X12_1.pdf"
    assert hc.search("27_1", "newas", 2025, q="Patil")["total"] == 0 and hc.search("27_1", "newas", 2025, q="Maharashtra")["total"] == 30
    assert hc.search("27_1", "newas", 2025, day="2025-03")["total"] == 5
    assert set(judgments.COURTS) and len(judgments.COURTS) == 25


def test_a_year_can_be_loaded_again_without_doubles(lists, tmp_path):
    p = lists.parent / "sc.parquet"
    db = str(tmp_path / "x.db")
    assert jindex.load_sc(db, 2013, str(p)) == 4 and jindex.load_sc(db, 2013, str(p)) == 4
    con = sqlite3.connect(db)
    assert con.execute("SELECT COUNT(*) FROM j").fetchone()[0] == 4 and con.execute("SELECT COUNT(*) FROM f").fetchone()[0] == 4


def test_closing_words():
    pages = ["Facts."] * 3 + ["For these reasons the appeal is allowed and the impugned order is set aside. No costs."]
    assert judgments.order_part(pages)[0][0] == 4
