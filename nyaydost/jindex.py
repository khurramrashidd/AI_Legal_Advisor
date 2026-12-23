"""Reads the open judgment lists (Parquet, CC BY 4.0, Dattam Labs) into small SQLite files.

Runs as its own short process, so that the memory it needs goes back to the system:

    python -m nyaydost.jindex sc --db FILE --years 1950-2026
    python -m nyaydost.jindex hc --db FILE --year 2025 --court 27_1 --bench newas

Only what is needed to find a judgment is kept: case number, citation, judges, date, result and link.
People's names are never put into the search index; only organisations and government bodies are."""

from __future__ import annotations

import argparse
import html
import os
import re
import sqlite3
import sys
import tempfile
from datetime import date

from .landmarks import CASES

ORG = re.compile(r"\b(?:state|union|govt|government|ltd|limited|bank|corporation|corpn|company|co|pvt|board|commission|university|committee|council|municipal\w*|association|assn|society|trust|insurance|assurance|authority|department|dept|ministry|directorate?|commissioner|collector|industries|mills|federation|institute|institution|railways?|electricity|panchayat|enterprises|motors|hospital|college|school|bureau|registrar|secretary|officer|temple|wakf|waqf|nigam|parishad|samiti|mandal|sangh|cooperative|co-operative|foundation|tribunal|court|election|customs|excise|income[- ]tax|revenue|police|llp|inc|plc|gmbh|traders|construction\w*|developers|builders|steel|cement|sugar|textiles?|chemicals?|pharma\w*|laborator\w+|electricals?|engineering|transport|airlines?|airports?|telecom\w*|media|newspapers?|exports?|imports?|refiner\w+|petroleum|oil|gas|power|coal|mines?|port|housing|development|nagar|zilla|central|reserve)\b|&", re.I)
SENSITIVE = re.compile(r"\brape|sexual|\bpocso\b|protection of children|prosecutrix|\b37[67][A-D]?\b.{0,30}(?:ipc|penal)|outrag\w+ .{0,20}modesty|juvenile|\bminor (?:girl|boy|child|victim)|custody of (?:the )?(?:minor|child)|guardians? and wards|adoption|matrimonial|divorce|restitution of conjugal|domestic violence|\b498-?A\b|dowry|\bhiv\b|surroga|abortion|termination of pregnancy|transgender", re.I)
SC_COLS = ["title", "description", "judge", "citation", "case_id", "cnr", "decision_date", "disposal_nature", "available_languages", "raw_html", "path", "nc_display"]
HC_COLS = ["title", "judge", "pdf_link", "cnr", "decision_date", "disposal_nature"]


def sides(title: str) -> list[str]:
    return [x.strip(" .,-") for x in re.split(r"\s+(?:versus|vs?\.?)\s+", title, flags=re.I) if x.strip(" .,-")][:2]


def is_org(name: str) -> bool:
    return bool(ORG.search(name))


def orgs(title: str) -> str:
    return " ".join(s for s in sides(title) if is_org(s))[:300]


def initials(name: str) -> str:
    name = re.sub(r"(?i)\b(?:and|&)\s+(?:ors?|others?|anr|another)\b.*|\b(?:mr|mrs|ms|smt|shri|sri|dr|kumari|km|miss|md|mohd|the)\b\.?|\(.*?\)", " ", name)
    out = "".join(w[0].upper() + "." for w in re.findall(r"[A-Za-z]+", name)[:4])
    return out or "X."


def masked(title: str) -> str:
    s = sides(title)
    return " v. ".join(x if is_org(x) else initials(x) for x in s) if s else ""


def iso(d) -> str:
    d = str(d or "").strip()
    m = re.search(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})", d)
    if m:
        a = (int(m[3]), int(m[2]), int(m[1]))
    else:
        m = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", d)
        if not m:
            return ""
        a = (int(m[1]), int(m[2]), int(m[3]))
    try:
        return date(*a).isoformat()
    except ValueError:
        return ""


def flat(raw: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", raw or ""))).strip()


def case_number(text: str) -> str:
    m = re.search(r"Case\s*No\.?\s*:?\s*(.{4,160}?)\s*(?:\||Disposal Nature|Decision Date|Bench\s*:|Direction Issue|$)", text, re.I)
    return re.sub(r"\s+", " ", m[1]).strip(" :|,-") if m else ""


KEEP_CAPS = set("LIC CBI NIA SBI BSE NSE ITC DLF MCD DDA BMC NCT CIT UPSC CBSE ONGC BHEL SAIL NTPC TV UP MP AP UT ED CPI BJP UCO HDFC ICICI IDBI PNB BSNL MTNL GAIL HMT NCB NGT UGC AICTE MCI SEBI RBI TRAI GST LLP II III IV VI VII JJ CJI".split())


def title_case(t: str) -> str:
    """Capitals from the court's list -> normal case; mixed-case text is left alone."""
    t = re.sub(r"\s+", " ", t or "").strip()
    if re.sub(r"\b(?:versus|vs?|Vs|and|others)\b", "", t).isupper():  # "A versus B" with the names in capitals
        small = {"OF", "AND", "THE", "IN", "FOR", "ON", "BY", "TO", "VERSUS", "VS"}

        def one(m):
            w = m[0]
            if w in small and m.start():
                return w.lower()
            return w if w in KEEP_CAPS or len(w) == 1 else w.capitalize()

        t = re.sub(r"[A-Z']+", one, t)
    return re.sub(r"\s+(?:versus|vs?\.?)\s+", " v. ", t, flags=re.I)[:300]


def score_landmarks(title: str, year: str) -> list[tuple[str, int]]:
    low, out = title.lower(), []
    words = set(re.findall(r"[a-z]{3,}", low))
    for c in CASES:
        if all(f in low for f in c["find"]) and year and abs(int(year) - c["year"]) <= 1:
            want = set(re.findall(r"[a-z]{3,}", c["name"].lower())) - {"state", "union", "india", "the"}
            out.append((c["slug"], 10 * (int(year) == c["year"]) + round(10 * len(want & words) / max(1, len(want)))))
    return out


SCHEMA_SC = """
CREATE TABLE IF NOT EXISTS j (id TEXT PRIMARY KEY, year INT, title TEXT, judge TEXT, cite TEXT, nc TEXT, caseno TEXT, date TEXT, result TEXT, langs TEXT, hide INT);
CREATE INDEX IF NOT EXISTS j_date ON j(date);
CREATE INDEX IF NOT EXISTS j_year ON j(year);
CREATE VIRTUAL TABLE IF NOT EXISTS f USING fts5(id UNINDEXED, cite, nc, caseno, judge, org);
CREATE TABLE IF NOT EXISTS lm (slug TEXT, id TEXT, score INT, PRIMARY KEY (slug, id));
CREATE TABLE IF NOT EXISTS years (year INT PRIMARY KEY, n INT, tag TEXT, at TEXT);
"""
SCHEMA_HC = """
CREATE TABLE h (id INTEGER PRIMARY KEY, title TEXT, caseno TEXT, judge TEXT, date TEXT, result TEXT, file TEXT, org TEXT, cnr TEXT);
CREATE INDEX h_date ON h(date);
CREATE INDEX h_cnr ON h(cnr);
"""


def nc_norm(v: str) -> str:
    m = re.search(r"(\d{4})\s*INSC\s*(\d+)", v or "", re.I)
    return f"{m[1]} INSC {m[2]}" if m else ""


def sc_row(r: dict, year: int):
    raw = flat(r.get("raw_html") or "")
    title = title_case(r.get("title") or "")
    if not r.get("path"):
        return None
    day = iso(r.get("decision_date"))
    about = f"{r.get('title') or ''} {r.get('description') or ''} {raw}"
    lms = score_landmarks(title, day[:4] or str(year))
    top = max((s for _, s in lms), default=0)
    hide = int(bool(SENSITIVE.search(about)) and top < 15)
    return {"id": str(r["path"]).split("#")[0], "year": year, "title": masked(title) if hide else title, "judge": title_case(r.get("judge") or ""), "cite": (r.get("citation") or "").strip()[:120], "nc": nc_norm(r.get("nc_display")) or nc_norm(r.get("case_id")), "caseno": case_number(raw)[:200], "date": day,
            "result": (r.get("disposal_nature") or "").strip()[:80], "langs": (r.get("available_languages") or "")[:200], "hide": hide, "org": orgs(title), "lm": lms}


def load_sc(db: str, year: int, path: str, tag: str = "") -> int:
    import pyarrow.parquet as pq

    con = sqlite3.connect(db, timeout=30)
    con.executescript(SCHEMA_SC)
    n = 0
    pf = pq.ParquetFile(path)
    cols = [c for c in SC_COLS if c in pf.schema_arrow.names]
    with con:
        con.execute("DELETE FROM f WHERE id IN (SELECT id FROM j WHERE year = ?)", (year,))
        con.execute("DELETE FROM lm WHERE id IN (SELECT id FROM j WHERE year = ?)", (year,))
        con.execute("DELETE FROM j WHERE year = ?", (year,))
        for batch in pf.iter_batches(batch_size=200, columns=cols):
            for r in batch.to_pylist():
                x = sc_row(r, year)
                if not x:
                    continue
                cur = con.execute("INSERT OR IGNORE INTO j VALUES (:id,:year,:title,:judge,:cite,:nc,:caseno,:date,:result,:langs,:hide)", {k: v for k, v in x.items() if k not in ("org", "lm")})
                if cur.rowcount:
                    n += 1
                    con.execute("INSERT INTO f VALUES (?,?,?,?,?,?)", (x["id"], x["cite"], x["nc"], x["caseno"], x["judge"], x["org"]))
                    con.executemany("INSERT OR REPLACE INTO lm VALUES (?,?,?)", [(s, x["id"], p) for s, p in x["lm"]])
        con.execute("INSERT OR REPLACE INTO years VALUES (?,?,?,datetime('now'))", (year, n, tag))
    con.close()
    return n


def hc_title(t: str) -> tuple[str, str]:
    """'WP/123/2020 of A Vs B' -> (case number, 'A.. v. B')"""
    t = re.sub(r"\s+", " ", t or "").strip()
    m = re.match(r"^([A-Za-z().&/ -]{1,40}?[/ -]?\d+[/ -]\d{4})\s*(?:of\s+)?(.*)$", t)
    return (m[1].strip(), m[2]) if m else ("", t)


def load_hc(db: str, path: str) -> int:
    import pyarrow.parquet as pq

    tmp = db + ".part"
    if os.path.exists(tmp):
        os.remove(tmp)
    con = sqlite3.connect(tmp)
    con.executescript("PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF;" + SCHEMA_HC)
    pf = pq.ParquetFile(path)
    cols = [c for c in HC_COLS if c in pf.schema_arrow.names]
    n = 0
    with con:
        for batch in pf.iter_batches(batch_size=1000, columns=cols):
            rows = []
            for r in batch.to_pylist():
                link = str(r.get("pdf_link") or "").split("#")[0].split("?")[0]
                if not link:
                    continue
                no, names = hc_title(r.get("title"))
                rows.append((masked(names)[:200], no, title_case(r.get("judge") or "")[:160], iso(r.get("decision_date")), str(r.get("disposal_nature") or "")[:60], link.rsplit("/", 1)[-1], orgs(names), str(r.get("cnr") or "")[:20]))
            con.executemany("INSERT INTO h (title, caseno, judge, date, result, file, org, cnr) VALUES (?,?,?,?,?,?,?,?)", rows)
            n += len(rows)
    con.close()
    os.replace(tmp, db)
    return n


def fetch(url: str, path: str, tag: str = "", max_mb: int = 60) -> str | None:
    """Downloads url to path. Returns its version tag, or None when unchanged or not there."""
    import httpx

    from .net import USER_AGENT

    heads = {"User-Agent": USER_AGENT} | ({"If-None-Match": tag} if tag else {})
    with httpx.stream("GET", url, headers=heads, timeout=httpx.Timeout(90, connect=15), follow_redirects=True) as r:
        if r.status_code in (304, 403, 404):
            return None
        r.raise_for_status()
        size = 0
        with open(path, "wb") as f:
            for chunk in r.iter_bytes(65536):
                size += len(chunk)
                if size > max_mb * 1024 * 1024:
                    raise RuntimeError("too big")
                f.write(chunk)
        return r.headers.get("ETag", "") or "none"


def build_sc(db: str, years: list[int], base: str, say=print) -> int:
    done = 0
    for y in years:
        con = sqlite3.connect(db, timeout=30)
        con.executescript(SCHEMA_SC)
        row = con.execute("SELECT tag FROM years WHERE year = ?", (y,)).fetchone()
        con.close()
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "m.parquet")
            try:
                tag = fetch(f"{base}/metadata/parquet/year={y}/metadata.parquet", p, row[0] if row else "")
                if tag is None:
                    say(f"{y}: no change" if row else f"{y}: not available")
                    continue
                say(f"{y}: {load_sc(db, y, p, tag)} judgments")
                done += 1
            except Exception as exc:  # noqa: BLE001 - one bad year must not stop the rest
                say(f"{y}: failed ({type(exc).__name__}: {str(exc)[:80]})")
    return done


def main(argv: list[str] | None = None) -> int:
    from . import config

    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="what", required=True)
    a = sub.add_parser("sc")
    a.add_argument("--db", required=True)
    a.add_argument("--years", default="1950-2100")
    b = sub.add_parser("hc")
    for k in ("--db", "--year", "--court", "--bench"):
        b.add_argument(k, required=True)
    o = ap.parse_args(argv)
    say = lambda m: print(m, flush=True)  # noqa: E731
    if o.what == "sc":
        lo, _, hi = o.years.partition("-")
        years = list(range(int(lo), min(int(hi or lo), date.today().year) + 1))[::-1]  # newest first
        build_sc(o.db, years, config.SC_BASE, say)
        return 0
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "m.parquet")
        try:
            tag = fetch(f"{config.HC_BASE}/metadata/parquet/year={o.year}/court={o.court}/bench={o.bench}/metadata.parquet", p, max_mb=config.HC_MAX_MB)
        except RuntimeError:
            return 4
        if tag is None:
            return 3
        say(str(load_hc(o.db, p)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
