"""Law student corner: bare Act quiz, old-to-new drill and case brief practice. Questions come from the
Acts themselves, so there is no hidden answer list to be wrong."""

from __future__ import annotations

import random
import re

from .landmarks import CASES
from .law import SHORT, library

QUIZ_ACTS = ("BNS", "BNSS", "BSA", "COI", "CPA")
MODES = ("section", "title", "old", "bail")


def _pool(act: str) -> list[dict]:
    lib = library()
    return [lib.sec[(act, n)] for n in lib.order[act] if len(lib.sec[(act, n)]["title"]) < 110 and not re.search(r"omitted|repealed|^\W*$", lib.sec[(act, n)]["title"], re.I)]


def quiz(act: str, mode: str, n: int, seed: int) -> list[dict]:
    """Questions with 4 options each. `a` is the index of the right one."""
    rnd, lib = random.Random(f"{seed}:{act}:{mode}"), library()
    out: list[dict] = []
    if mode == "old":
        code = {"BNS": "IPC", "BNSS": "CRPC", "BSA": "IEA"}.get(act)
        if not code:
            return quiz(act, "section", n, seed)
        rows = [r for r in lib.convert_rows(code) if len(r["nums"]) == 1 and len(r["subject"]) > 8]
        nums = sorted({r["nums"][0] for r in rows})
        for r in rnd.sample(rows, min(n, len(rows))):
            right = r["nums"][0]
            opts = rnd.sample([x for x in nums if x != right], 3) + [right]
            rnd.shuffle(opts)
            out.append({"q": f"{r['old']}: {r['subject']}", "ask": "new", "opts": [f"{act} {o}" for o in opts], "a": opts.index(right), "ref": [act, right], "why": f"{r['old']} = {act} {r['new']}"})
        return out
    if mode == "bail" and act == "BNS":
        rows = [(k, v) for k, v in lib.offences.items() if (act, re.match(r"\d+[A-Z]*", k)[0]) in lib.sec]
        for k, v in rnd.sample(rows, min(n, len(rows))):
            s = lib.sec[(act, re.match(r"\d+[A-Z]*", k)[0])]
            i = (0 if v[0] else 2) + (0 if v[1] else 1)
            out.append({"q": f"BNS {k}: {s['title']}", "ask": "bail", "opts": ["cb", "cn", "nb", "nn"], "a": i, "ref": [act, s["no"]], "why": f"First Schedule, BNSS: tried by {v[2]}"})
        return out
    pool = _pool(act)
    for s in rnd.sample(pool, min(n, len(pool))):
        near = [x for x in pool if x["title"] != s["title"]]
        i = min(range(len(near)), key=lambda k: abs(k - pool.index(s)))
        wrong = rnd.sample(near[max(0, i - 12): i + 13], 3)
        opts = [*wrong, s]
        rnd.shuffle(opts)
        name = SHORT[act]
        if mode == "title":
            out.append({"q": f"{name} {s['no']}", "ask": "what", "opts": [x["title"] for x in opts], "a": opts.index(s), "ref": [act, s["no"]], "why": s["title"]})
        else:
            out.append({"q": s["title"], "ask": "which", "opts": [f"{name} {x['no']}" for x in opts], "a": opts.index(s), "ref": [act, s["no"]], "why": f"{name} {s['no']}"})
    return out


def brief_case(slug: str) -> dict | None:
    return next((c for c in CASES if c["slug"] == slug), None)


def brief_check(slug: str, issue: str, held: str) -> dict:
    """A simple check of a case brief: which key ideas of our own summary are covered."""
    c = brief_case(slug)
    if not c:
        return {}
    stop = set("the a an of to in and or is are be it its for on not can may must only with by from that this when if as at was were has have but no than than".split())
    words = lambda t: {w[:6] for w in re.findall(r"[a-z]{4,}", t.lower()) if w not in stop}  # noqa: E731
    want = words(c["text"][0])
    got = words(issue + " " + held)
    hit = want & got
    return {"score": round(100 * min(1, len(hit) / max(1, 0.55 * len(want)))), "case": c, "long": len((issue + held).split()), "question": bool(re.search(r"\?|whether|क्या|کیا", issue, re.I))}
