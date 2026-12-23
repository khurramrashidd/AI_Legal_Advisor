"""Finds judgments: a local index of every reported Supreme Court judgment (1950 onwards) and High Court
lists that are fetched when somebody opens them. The PDFs stay with the open data set and open from there.

Data: Dattam Labs, "Indian Supreme Court Judgments" and "Indian High Court Judgments", CC BY 4.0."""

from __future__ import annotations

import gzip
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import threading
import time
from contextlib import closing
from datetime import date
from pathlib import Path

import httpx

from . import ROOT, config
from .net import USER_AGENT, client

FIRST_YEAR = 1950
PAGE = 20
COURTS = {
    "9_13": ("Allahabad High Court", [("cisdb_16012018", "Prayagraj (Allahabad)"), ("cishclko", "Lucknow")]), "28_2": ("Andhra Pradesh High Court", [("aphc", "Amaravati")]),
    "27_1": ("Bombay High Court", [("newas", "Mumbai, appellate side"), ("newos", "Mumbai, original side"), ("newos_spl", "Mumbai, original side (special)"), ("hcaurdb", "Aurangabad"), ("hcbgoa", "Goa"), ("kolhcdb", "Kolhapur"), ("testcase", "Bench named \"testcase\" in the source")]),
    "19_16": ("Calcutta High Court", [("calcutta_appellate_side", "Appellate side"), ("calcutta_original_side", "Original side"), ("calcutta_circuit_bench_at_jalpaiguri", "Jalpaiguri"), ("calcutta_circuit_bench_at_port_blair", "Port Blair")]),
    "22_18": ("Chhattisgarh High Court", [("cghccisdb", "Bilaspur")]), "7_26": ("Delhi High Court", [("dhcdb", "New Delhi")]), "18_6": ("Gauhati High Court", [("asghccis", "Guwahati"), ("nlghccis", "Kohima"), ("azghccis", "Aizawl"), ("arghccis", "Itanagar")]),
    "24_17": ("Gujarat High Court", [("gujarathc", "Ahmedabad")]), "2_5": ("Himachal Pradesh High Court", [("cmis", "Shimla")]), "1_12": ("Jammu, Kashmir and Ladakh High Court", [("jammuhc", "Jammu"), ("kashmirhc", "Srinagar")]), "20_7": ("Jharkhand High Court", [("jhar_pg", "Ranchi")]),
    "29_3": ("Karnataka High Court", [("karnataka_bng_old", "Bengaluru"), ("karhcdharwad", "Dharwad"), ("karhckalaburagi", "Kalaburagi")]), "32_4": ("Kerala High Court", [("highcourtofkerala", "Kochi")]), "23_23": ("Madhya Pradesh High Court", [("mphc_db_jbp", "Jabalpur"), ("mphc_db_ind", "Indore"), ("mphc_db_gwl", "Gwalior")]),
    "33_10": ("Madras High Court", [("hc_cis_mas", "Chennai"), ("mdubench", "Madurai")]), "14_25": ("Manipur High Court", [("manipurhc_pg", "Imphal")]), "17_21": ("Meghalaya High Court", [("meghalaya", "Shillong")]), "21_11": ("Orissa High Court", [("cisnc", "Cuttack")]), "10_8": ("Patna High Court", [("patnahcucisdb94", "Patna")]),
    "3_22": ("Punjab and Haryana High Court", [("phhc", "Chandigarh")]), "8_9": ("Rajasthan High Court", [("rhcjodh240618", "Jodhpur"), ("jaipur", "Jaipur")]), "11_24": ("Sikkim High Court", [("sikkimhc_pg", "Gangtok")]), "36_29": ("Telangana High Court", [("taphc", "Hyderabad")]), "16_20": ("Tripura High Court", [("thcnc", "Agartala")]), "5_15": ("Uttarakhand High Court", [("ukhcucis_pg", "Nainital")]),
}
OFFICIAL = [("Supreme Court: latest judgments", "https://www.sci.gov.in/latest-orders/"), ("e-SCR: official Supreme Court Reports", "https://scr.sci.gov.in"), ("eCourts judgments: all High Courts", "https://judgments.ecourts.gov.in"), ("eCourts: case status of district courts", "https://services.ecourts.gov.in")]


def bench_name(court: str, bench: str) -> str:
    return next((n for b, n in COURTS[court][1] if b == bench), bench)


def sc_pdf(year: int, jid: str) -> str:
    return f"{config.SC_BASE}/data/pdf/year={year}/english/{jid}_EN.pdf"


def hc_pdf(year: int, court: str, bench: str, file: str) -> str:
    return f"{config.HC_BASE}/data/pdf/year={year}/court={court}/bench={bench}/{file}"


def quiet_env() -> dict:
    keep = ("PATH", "SYSTEMROOT", "TEMP", "TMP", "TMPDIR", "HOME", "LANG", "HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY", "SSL_CERT_FILE", "REQUESTS_CA_BUNDLE", "LD_LIBRARY_PATH", "NYAYDOST_SC_BASE", "NYAYDOST_HC_BASE", "NYAYDOST_HC_MAX_MB")
    env = {k: v for k, v in os.environ.items() if k.upper() in keep}
    return env | {"PYTHONPATH": str(ROOT), "OMP_NUM_THREADS": "1", "ARROW_DEFAULT_MEMORY_POOL": "system", "PYTHONIOENCODING": "utf-8"}


def nice(args: list[str]) -> list[str]:
    return ["nice", "-n", "10", *args] if shutil.which("nice") and os.name == "posix" else args


class SupremeCourt:
    """The index file. It is filled in the background: first from a ready-made copy, then year by year."""

    def __init__(self, folder: str | None = None):
        self.folder = Path(folder or config.CACHE_DIR)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.path = self.folder / "sc.db"
        self.busy = False
        self.note = ""
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()
        self._status: tuple[float, dict] = (0, {})

    def con(self) -> sqlite3.Connection:
        c = sqlite3.connect(f"file:{self.path.as_posix()}?mode=ro", uri=True, timeout=5)
        c.row_factory = sqlite3.Row
        return c

    def status(self) -> dict:
        if time.time() - self._status[0] < 20 and self._status[1]:
            return self._status[1] | {"busy": self.busy}
        out = {"years": 0, "count": 0, "latest": "", "total_years": date.today().year - FIRST_YEAR + 1, "busy": self.busy}
        if self.path.exists():
            try:
                with closing(self.con()) as c:
                    y = c.execute("SELECT COUNT(*), COALESCE(SUM(n), 0) FROM years").fetchone()
                    out |= {"years": y[0], "count": y[1], "latest": c.execute("SELECT MAX(date) FROM j WHERE date <= ?", (date.today().isoformat(),)).fetchone()[0] or ""}
            except sqlite3.Error:
                pass
        self._status = (time.time(), out)
        return out

    # -------------------------------------------------------------- filling the index
    def start(self) -> None:
        """Begins or refreshes the index in the background. Safe to call on every request."""
        if config.net_offline():
            return
        with self._lock:
            if self._thread and self._thread.is_alive():
                return
            if time.time() < getattr(self, "_again", 0):
                return
            self._again = time.time() + 6 * 3600
            self._thread = threading.Thread(target=self._fill, name="judgment-index", daemon=True)
            self._thread.start()

    def _fill(self) -> None:
        self.busy = True
        try:
            if not self.path.exists():
                self._ready_made()
            this = date.today().year
            have = self._years()
            missing = [y for y in range(FIRST_YEAR, this + 1) if y not in have]
            ranges = [(this - 1, this)] + ([(min(missing), max(missing))] if missing else [])
            for lo, hi in ranges:
                run = subprocess.Popen(nice([sys.executable, "-m", "nyaydost.jindex", "sc", "--db", str(self.path), "--years", f"{lo}-{hi}"]), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=quiet_env(), cwd=str(ROOT))
                for line in run.stdout or []:
                    self.note = line.strip()[:200]
                    self._status = (0, {})
                run.wait()
            if len(self._years()) < 60:
                self._again = time.time() + 900  # not complete: try again in 15 minutes
        except Exception as exc:  # noqa: BLE001 - the site works without the index
            self.note = f"{type(exc).__name__}: {str(exc)[:120]}"
            self._again = time.time() + 900
        finally:
            self.busy = False
            self._status = (0, {})

    def _years(self) -> set[int]:
        if not self.path.exists():
            return set()
        try:
            with closing(self.con()) as c:
                return {r[0] for r in c.execute("SELECT year FROM years")}
        except sqlite3.Error:
            return set()

    def _ready_made(self) -> None:
        tmp, gz = self.folder / "sc.part", self.folder / "sc.gz"
        try:
            local = ROOT / "data" / "sc-index.db.gz"
            if local.exists():
                shutil.copy(local, gz)
            else:
                with httpx.stream("GET", config.INDEX_URL, headers={"User-Agent": USER_AGENT}, timeout=httpx.Timeout(90, connect=15), follow_redirects=True) as r:
                    r.raise_for_status()
                    with open(gz, "wb") as f:
                        for chunk in r.iter_bytes(65536):
                            f.write(chunk)
            with gzip.open(gz, "rb") as a, open(tmp, "wb") as b:
                shutil.copyfileobj(a, b, 1 << 20)
            with closing(sqlite3.connect(tmp)) as c:
                if c.execute("SELECT COUNT(*) FROM years").fetchone()[0] < 1:
                    raise ValueError("empty index")
            os.replace(tmp, self.path)
        except Exception as exc:  # noqa: BLE001 - no ready-made copy yet: build it here
            self.note = f"No ready-made index ({type(exc).__name__}); building it now"
        finally:
            for p in (gz, tmp):
                p.unlink(missing_ok=True)

    # -------------------------------------------------------------- reading it
    def search(self, q: str = "", year: str = "", judge: str = "", result: str = "", page: int = 1, hidden: set[str] | frozenset = frozenset()) -> dict:
        out = {"rows": [], "total": 0, "page": page, "person": False}
        if not self.path.exists():
            return out
        where, args, join, order = [], [], "", "j.date DESC, j.id"
        terms = []
        exact = re.search(r"(\d{4})\s*INSC\s*(\d+)", q, re.I)
        if exact:
            where.append("j.nc = ?")
            args.append(f"{exact[1]} INSC {int(exact[2])}")
        else:
            for w in re.findall(r"[A-Za-z0-9]+", q):
                if w.lower() not in ("no", "nos", "of", "the", "v", "vs", "versus", "and", "scr", "s", "c", "r", "in"):
                    terms.append(f'{{cite nc caseno org}} : "{w}"' + ("*" if len(w) > 3 and w.isalpha() else ""))
        for w in re.findall(r"[A-Za-z]+", judge):
            if w.lower() not in ("justice", "mr", "ms", "dr", "hon", "honble", "j", "ji"):
                terms.append(f'{{judge}} : "{w}"')
        if terms:
            join = "JOIN f ON f.id = j.id"
            where.append("f MATCH ?")
            args.append(" AND ".join(terms))
        if year.isdigit():
            where.append("(j.year = ? OR substr(j.date, 1, 4) = ?)")
            args += [int(year), year]
        if result:
            where.append("j.result LIKE ?")
            args.append(f"%{result}%")
        cond = ("WHERE " + " AND ".join(where)) if where else ""
        try:
            with closing(self.con()) as c:
                out["total"] = c.execute(f"SELECT COUNT(*) FROM j {join} {cond}", args).fetchone()[0]
                rows = c.execute(f"SELECT j.* FROM j {join} {cond} ORDER BY {order} LIMIT ? OFFSET ?", (*args, PAGE, (page - 1) * PAGE)).fetchall()
        except sqlite3.Error:
            return out
        out["rows"] = [self._row(r) for r in rows if f"sc:{r['id']}" not in hidden]
        out["person"] = bool(q) and not out["total"] and not re.search(r"\d", q)
        return out

    @staticmethod
    def _row(r) -> dict:
        d = dict(r)
        d["pdf"] = sc_pdf(d["year"], d["id"])
        return d

    def get(self, jid: str) -> dict | None:
        if not self.path.exists():
            return None
        try:
            with closing(self.con()) as c:
                r = c.execute("SELECT * FROM j WHERE id = ?", (jid,)).fetchone()
            return self._row(r) if r else None
        except sqlite3.Error:
            return None

    def landmark(self, slug: str) -> list[dict]:
        if not self.path.exists():
            return []
        try:
            with closing(self.con()) as c:
                rows = c.execute("SELECT j.*, lm.score FROM lm JOIN j ON j.id = lm.id WHERE lm.slug = ? ORDER BY lm.score DESC, j.date LIMIT 8", (slug,)).fetchall()
            best = rows[0]["score"] if rows else 0
            return [self._row(r) for r in rows if r["score"] >= best - 2]
        except sqlite3.Error:
            return []


class HighCourts:
    """One list = one court, bench and year. Fetched once, kept on disk, the oldest ones removed."""

    def __init__(self, folder: str | None = None):
        self.folder = Path(folder or config.CACHE_DIR)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.jobs: dict[str, str] = {}  # key -> working | none | big | failed
        self._lock = threading.Lock()
        self._gate = threading.Semaphore(1)

    @staticmethod
    def key(court: str, bench: str, year: int) -> str:
        return f"hc-{court}-{bench}-{year}"

    def path(self, key: str) -> Path:
        return self.folder / f"{key}.db"

    def state(self, court: str, bench: str, year: int) -> str:
        """ready | working | none | big | failed | new"""
        k = self.key(court, bench, year)
        p = self.path(k)
        if p.exists():
            fresh = year < date.today().year or time.time() - p.stat().st_mtime < 86400
            if fresh or self.jobs.get(k) == "working":
                return "ready"
            return "new"
        return self.jobs.get(k, "new")

    def open(self, court: str, bench: str, year: int) -> str:
        st = self.state(court, bench, year)
        if st not in ("new", "failed") or config.net_offline():
            return st
        k = self.key(court, bench, year)
        with self._lock:
            if self.jobs.get(k) == "working":
                return "working"
            self.jobs[k] = "working"
        threading.Thread(target=self._load, args=(k, court, bench, year), daemon=True).start()
        return "ready" if self.path(k).exists() else "working"

    def _load(self, k: str, court: str, bench: str, year: int) -> None:
        with self._gate:
            try:
                r = subprocess.run(nice([sys.executable, "-m", "nyaydost.jindex", "hc", "--db", str(self.path(k)), "--year", str(year), "--court", court, "--bench", bench]), capture_output=True, text=True, timeout=900, env=quiet_env(), cwd=str(ROOT))
                self.jobs[k] = {0: "ready", 3: "none", 4: "big"}.get(r.returncode, "failed")
            except (subprocess.TimeoutExpired, OSError):
                self.jobs[k] = "failed"
            if self.jobs[k] == "ready":
                self.jobs.pop(k)
                old = sorted(self.folder.glob("hc-*.db"), key=lambda p: p.stat().st_atime)
                for p in old[: max(0, len(old) - config.HC_KEEP)]:
                    if p.name != f"{k}.db":
                        p.unlink(missing_ok=True)

    def con(self, k: str) -> sqlite3.Connection:
        c = sqlite3.connect(f"file:{self.path(k).as_posix()}?mode=ro", uri=True, timeout=5)
        c.row_factory = sqlite3.Row
        return c

    def search(self, court: str, bench: str, year: int, q: str = "", judge: str = "", day: str = "", page: int = 1, hidden: set[str] | frozenset = frozenset()) -> dict:
        k = self.key(court, bench, year)
        where, args = [], []
        for w in re.findall(r"[A-Za-z0-9]+", q)[:6]:
            if w.isdigit():  # a whole number inside the case number
                where.append("(' ' || replace(replace(replace(caseno, '/', ' '), '-', ' '), '.', ' ') || ' ') LIKE ? OR cnr = ?")
                args += [f"% {w} %", w]
            else:
                where.append("(caseno LIKE ? OR org LIKE ? OR cnr LIKE ?)")
                args += [f"%{w}%", f"%{w}%", f"{w}%"]
        for w in re.findall(r"[A-Za-z]+", judge)[:4]:
            if w.lower() not in ("justice", "mr", "ms", "dr", "honourable", "honble", "the"):
                where.append("judge LIKE ?")
                args.append(f"%{w}%")
        if re.fullmatch(r"\d{4}-\d\d(?:-\d\d)?", day):
            where.append("date LIKE ?")
            args.append(day + "%")
        cond = ("WHERE " + " AND ".join(f"({w})" for w in where)) if where else ""
        with closing(self.con(k)) as c:
            total = c.execute(f"SELECT COUNT(*) FROM h {cond}", args).fetchone()[0]
            rows = c.execute(f"SELECT * FROM h {cond} ORDER BY date DESC, id LIMIT ? OFFSET ?", (*args, PAGE, (page - 1) * PAGE)).fetchall()
        os.utime(self.path(k), (time.time(), self.path(k).stat().st_mtime))
        out = [dict(r) | {"pdf": hc_pdf(year, court, bench, r["file"]), "ref": f"hc:{court}:{bench}:{year}:{r['file']}"} for r in rows]
        return {"rows": [r for r in out if r["ref"] not in hidden], "total": total, "page": page}

    def get(self, court: str, bench: str, year: int, file: str) -> dict | None:
        k = self.key(court, bench, year)
        if not self.path(k).exists():
            return None
        with closing(self.con(k)) as c:
            r = c.execute("SELECT * FROM h WHERE file = ?", (file,)).fetchone()
        return dict(r) | {"pdf": hc_pdf(year, court, bench, file)} if r else None


_text: dict[str, tuple[float, list[str]]] = {}
_text_gate = threading.Semaphore(1)


def pdf_text(url: str, transport=None) -> list[str]:
    """The pages of a judgment PDF as text. Only addresses of the two open data sets are fetched."""
    from .reader import Unreadable, pdf_pages

    if not url.startswith((config.SC_BASE + "/", config.HC_BASE + "/")) or config.net_offline() and transport is None:
        raise Unreadable("err_judgment")
    hit = _text.get(url)
    if hit:
        return hit[1]
    with _text_gate:
        try:
            with client(transport) as c, c.stream("GET", url) as r:
                if r.status_code != 200:
                    raise Unreadable("err_judgment")
                raw = b""
                for chunk in r.iter_bytes(65536):
                    raw += chunk
                    if len(raw) > 15 * 1024 * 1024:
                        raise Unreadable("err_judgment_big")
        except httpx.HTTPError as exc:
            raise Unreadable("err_judgment") from exc
        pages = pdf_pages(raw, 150)
    if sum(len(p) for p in pages) < 200:
        raise Unreadable("err_scan")
    _text[url] = (time.time(), pages)
    while len(_text) > 6:
        _text.pop(min(_text, key=lambda k: _text[k][0]))
    return pages


def order_part(pages: list[str]) -> list[tuple[int, str]]:
    """The court's own closing words: the last paragraphs that say what is ordered, with page numbers."""
    rx = re.compile(r"\b(?:appeals?|petitions?|applications?|suit|writ|conviction|sentence|impugned (?:order|judgment)|matter)\b[^.]{0,160}\b(?:allowed|dismissed|disposed|set aside|quashed|upheld|confirmed|remanded|restored|acquitted|granted|rejected)\b[^.]{0,200}\.", re.I)
    out = []
    for i in range(len(pages), max(0, len(pages) - 4), -1):
        t = re.sub(r"\s+", " ", pages[i - 1])
        for m in reversed(list(rx.finditer(t))):
            out.append((i, m[0].strip()))
            if len(out) == 3:
                return out[::-1]
    return out[::-1]


def api_row(r: dict) -> dict:
    return json.loads(json.dumps({"id": r["id"], "title": r["title"], "case_number": r["caseno"], "citation": r["cite"], "neutral_citation": r["nc"], "judges": r["judge"], "decided": r["date"], "result": r["result"], "pdf": r["pdf"]}))
