"""Accounts, the synced case file, notices about law changes, removal requests and feedback."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import UTC, datetime, timedelta, timezone

from .store import Store

IST = timezone(timedelta(hours=5, minutes=30))
MAX_FILE = 200_000  # characters of one person's case file
MAX_CASES = 40


class Problem(Exception):
    def __init__(self, key: str, **params):
        super().__init__(key)
        self.key, self.params = key, params


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def today():
    return datetime.now(IST).date()


def clean(v, limit: int = 200) -> str:
    v = re.sub(r"[\x00-\x08\x0b-\x1f\x7f\u200b\u202a-\u202e\u2066-\u2069]", "", str(v or "").replace("\r", ""))
    return v.strip()[:limit]


def user_id(google_uid: str) -> str:
    return "u" + hashlib.sha256(f"nyaydost:{google_uid}".encode()).hexdigest()[:24]


def good_name(v) -> str:
    v = re.sub(r"\s+", " ", clean(v, 40))
    if len(v) < 2 or re.search(r"https?:|www\.|\d{7,}|[<>]", v):
        raise Problem("err_name")
    return v


def sign_in(st: Store, google_uid: str, name: str, email: str, verified: bool, admins: set[str]) -> dict:
    uid = user_id(google_uid)
    admin = bool(verified and email.lower() in admins)
    cur = st.get("users", uid)
    if cur and cur.get("blocked"):
        raise Problem("err_blocked")
    if cur:
        return st.update("users", uid, admin=admin, seen=now()) or cur
    try:
        shown = good_name(name)
    except Problem:
        shown = "Friend"
    st.insert("users", {"name": shown, "admin": admin, "created": now(), "seen": now(), "file": "", "rev": 0}, uid)
    return st.get("users", uid)


# ------------------------------------------------------------------ the case file
KINDS = ("court", "rti", "consumer", "police", "notice", "bank", "work", "other")


def tidy_file(data) -> dict:
    """Keeps only the fields the case file knows, with sensible sizes."""
    if not isinstance(data, dict):
        raise Problem("err_form")
    out = {"cases": [], "marks": []}
    for c in (data.get("cases") or [])[:MAX_CASES]:
        if not isinstance(c, dict):
            continue
        item = {"id": re.sub(r"\W", "", clean(c.get("id"), 24)) or "x", "title": clean(c.get("title"), 120), "kind": c.get("kind") if c.get("kind") in KINDS else "other", "no": clean(c.get("no"), 80), "place": clean(c.get("place"), 120), "start": clean(c.get("start"), 10), "notes": clean(c.get("notes"), 3000), "done": bool(c.get("done")), "at": int(c.get("at") or 0) if str(c.get("at") or 0).isdigit() else 0, "dates": [], "papers": []}
        for d in (c.get("dates") or [])[:60]:
            if isinstance(d, dict) and re.fullmatch(r"\d{4}-\d\d-\d\d", str(d.get("d", ""))):
                item["dates"].append({"d": d["d"], "t": clean(d.get("t"), 200), "ok": bool(d.get("ok"))})
        for p in (c.get("papers") or [])[:60]:
            if isinstance(p, dict):
                item["papers"].append({"t": clean(p.get("t"), 160), "ok": bool(p.get("ok"))})
        out["cases"].append(item)
    for m in (data.get("marks") or [])[:200]:
        if isinstance(m, dict) and str(m.get("u", "")).startswith("/") and not str(m["u"]).startswith("//"):
            out["marks"].append({"u": clean(m["u"], 200), "t": clean(m.get("t"), 160)})
    return out


def save_file(st: Store, uid: str, data, rev) -> dict:
    u = st.get("users", uid) or {}
    f = tidy_file(data)
    raw = json.dumps(f, ensure_ascii=False)
    if len(raw) > MAX_FILE:
        raise Problem("err_full")
    if str(rev) != str(u.get("rev", 0)):  # another device saved in between: join both, newest edit of each case wins
        old = json.loads(u.get("file") or "{}")
        by = {c["id"]: c for c in old.get("cases", [])}
        for c in f["cases"]:
            if c["id"] not in by or c["at"] >= by[c["id"]].get("at", 0):
                by[c["id"]] = c
        marks = {m["u"]: m for m in old.get("marks", []) + f["marks"]}
        f = {"cases": list(by.values())[:MAX_CASES], "marks": list(marks.values())[:200]}
        raw = json.dumps(f, ensure_ascii=False)
        if len(raw) > MAX_FILE:
            raise Problem("err_full")
    new = int(u.get("rev", 0)) + 1
    st.update("users", uid, file=raw, rev=new)
    return {"file": f, "rev": new}


def load_file(u: dict) -> dict:
    return {"file": json.loads(u.get("file") or '{"cases": [], "marks": []}'), "rev": u.get("rev", 0)}


def delete_account(st: Store, uid: str) -> None:
    for x in st.where("feedback", uid=uid):
        st.delete("feedback", x["id"])
    st.delete("users", uid)


def export(u: dict) -> dict:
    return {"name": u["name"], "created": u["created"], **load_file(u)["file"]}


# ------------------------------------------------------------------ public posts and requests
def notices(st: Store) -> list[dict]:
    return sorted(st.all("notices"), key=lambda n: n["date"], reverse=True)


def add_notice(st: Store, f: dict) -> None:
    title, text, link = clean(f.get("title"), 160), clean(f.get("text"), 2000), clean(f.get("link"), 300)
    if len(title) < 5 or len(text) < 10 or link and not re.match(r"https://", link):
        raise Problem("err_form")
    st.insert("notices", {"title": title, "text": text, "link": link, "date": clean(f.get("date"), 10) or today().isoformat(), "guides": [g for g in clean(f.get("guides"), 200).replace(" ", "").split(",") if g]})


def hidden_refs(st: Store) -> frozenset:
    return frozenset(x["ref"] for x in st.all("hidden"))


def ask_removal(st: Store, f: dict) -> str:
    ref, why, contact = clean(f.get("ref"), 300), clean(f.get("why"), 2000), clean(f.get("contact"), 120)
    if len(ref) < 5 or len(why) < 15 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+|[+\d][\d -]{8,15}", contact):
        raise Problem("err_form")
    return st.insert("removals", {"ref": ref, "why": why, "contact": contact, "at": now(), "state": "new"})


def settle_removal(st: Store, rid: str, hide: bool) -> None:
    r = st.get("removals", rid)
    if not r:
        return
    if hide and re.match(r"(sc|hc):", r["ref"]):
        st.insert("hidden", {"ref": r["ref"], "at": now()}, hashlib.sha256(r["ref"].encode()).hexdigest()[:20])
    st.update("removals", rid, state="hidden" if hide else "kept", contact="", why="")  # nothing personal is kept after the decision


def add_feedback(st: Store, uid: str, text, page) -> None:
    text = clean(text, 1500)
    if len(text) < 5:
        raise Problem("err_short")
    st.insert("feedback", {"uid": uid, "text": text, "page": clean(page, 120), "at": now()})
