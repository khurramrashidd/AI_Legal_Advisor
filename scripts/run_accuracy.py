"""Measures how often the search behind every answer finds the right section and guide.

    python scripts/run_accuracy.py            # prints the result
    python scripts/run_accuracy.py --save     # also writes data/accuracy.json for the /accuracy page

No AI is used, so the result is the same on every computer. Two lists are kept apart:
data/accuracy_questions.json was used while the word lists were being improved; data/accuracy_new.json was
written after that work stopped, so its (lower) result is the fair one."""

import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from nyaydost import APP_VERSION, ask  # noqa: E402


def run(name: str = "accuracy_questions.json") -> dict:
    rows, t3, t7, n, g_ok, g_n = [], 0, 0, 0, 0, 0
    for q, want, guide in json.loads((ROOT / "data" / name).read_text(encoding="utf-8")):
        gs, secs = ask.find(q)
        got = [f"{s['act']} {s['no']}" for s in secs]
        ok = True
        if want:
            n += 1
            t3 += any(x in got[:3] for x in want)
            ok = any(x in got for x in want)
            t7 += ok
        if guide:
            g_n += 1
            hit = bool(gs) and gs[0]["key"] == guide
            g_ok += hit
            ok = ok and hit
        rows.append({"q": q, "want": want + ([f"guide: {guide}"] if guide else []), "got": ([f"guide: {gs[0]['key']}"] if gs else []) + got, "ok": ok})
    return {"n": len(rows), "with_section": n, "with_guide": g_n, "top3": round(100 * t3 / n), "top7": round(100 * t7 / n), "guide": round(100 * g_ok / g_n), "date": date.today().isoformat(), "version": APP_VERSION, "rows": rows}


if __name__ == "__main__":
    old, new = run(), run("accuracy_new.json")
    for x in old["rows"] + new["rows"]:
        if not x["ok"]:
            print("missed:", x["q"], "| wanted", x["want"], "| got", x["got"])
    for name, r in (("questions used while building", old), ("questions written afterwards", new)):
        print(name, {k: v for k, v in r.items() if k != "rows"})
    if "--save" in sys.argv:
        (ROOT / "data" / "accuracy.json").write_text(json.dumps({"new": new, "old": old}, ensure_ascii=False, indent=1), encoding="utf-8")
