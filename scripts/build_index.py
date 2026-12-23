"""Builds the Supreme Court index once, as one small file, so that the website starts with every judgment.

    python scripts/build_index.py          # writes sc-index.db.gz (about 5 to 10 minutes, about 45 MB of downloads)

GitHub runs this by itself every week (.github/workflows/judgments.yml) and publishes the file as a release;
the website downloads it when it starts. You only need to run it yourself to try it out."""

import gzip
import shutil
import sqlite3
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from nyaydost import config, jindex  # noqa: E402

OUT = ROOT / "sc-index.db.gz"


def main() -> int:
    db = ROOT / "instance" / "build-sc.db"
    db.parent.mkdir(exist_ok=True)
    db.unlink(missing_ok=True)
    jindex.build_sc(str(db), list(range(1950, date.today().year + 1)), config.SC_BASE, lambda m: print(m, flush=True))
    con = sqlite3.connect(db)
    years, n = con.execute("SELECT COUNT(*), COALESCE(SUM(n), 0) FROM years").fetchone()
    con.execute("INSERT INTO f(f) VALUES ('optimize')")
    con.commit()
    con.execute("VACUUM")
    con.close()
    if years < 70:
        print(f"Only {years} years could be read, so no file was written. Check the internet connection and try again.")
        return 1
    with open(db, "rb") as a, gzip.open(OUT, "wb", 9) as b:
        shutil.copyfileobj(a, b, 1 << 20)
    db.unlink()
    print(f"{OUT.name}: {n} judgments, {years} years, {OUT.stat().st_size / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
