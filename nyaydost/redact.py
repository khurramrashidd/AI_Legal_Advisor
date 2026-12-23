"""Hides personal details before any text goes to an AI service. The person sees the hidden version first."""

from __future__ import annotations

import re

RULES = [
    ("EMAIL", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")),
    ("UPI", re.compile(r"\b[\w.-]{2,}@[a-z]{2,}\b", re.I)),
    ("PAN", re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b", re.I)),
    ("GSTIN", re.compile(r"\b\d{2}[A-Z]{5}\d{4}[A-Z]\w{3}\b", re.I)),
    ("PASSPORT", re.compile(r"\b[A-PR-WY][0-9]{7}\b")),
    ("VOTER-ID", re.compile(r"\b[A-Z]{3}\d{7}\b")),
    ("VEHICLE", re.compile(r"\b[A-Z]{2}[ -]?\d{1,2}[ -]?[A-Z]{1,3}[ -]?\d{4}\b")),
    ("ID", re.compile(r"(?<![\d.,])(?:\d[ -]?){11}\d(?![\d,])")),
    ("PHONE", re.compile(r"(?<!\d)(?:\+?91[ -]?|0)?[6-9]\d{4}[ -]?\d{5}(?!\d)")),
    ("NUMBER", re.compile(r"(?<![\d.,/-])\d{9,18}(?![\d,])")),
    ("PIN", re.compile(r"(?<=[-– ])\d{6}(?=\b)(?!,)")),
]
TITLE = r"(?:Mr|Mrs|Ms|Miss|Shri|Smt|Sri|Dr|Kumari|Adv|Advocate|Md|Mohd|Master|Prof)\.?"
CAP = r"[A-Z][a-zA-Z'.]+"
NAME_RULES = [
    re.compile(rf"\b{TITLE}\s+{CAP}(?:\s+{CAP}){{0,3}}"),
    re.compile(rf"(?i:\b(?:s/o|d/o|w/o|c/o|son of|daughter of|wife of|resident of|residing at)\b)[ :]*{CAP}(?:\s+{CAP}){{0,3}}"),
    re.compile(rf"(?i:\b(?:my name is|i am|i,|name\s*[:\-]|between|tenant\s*[:\-]|landlord\s*[:\-]|employee\s*[:\-]|employer\s*[:\-]))\s*{CAP}(?:\s+{CAP}){{1,3}}"),
    re.compile(r"(?:श्री|श्रीमती|सुश्री|कुमारी|डॉ\.?|मोहम्मद)\s+[\u0900-\u097f]+(?:\s+[\u0900-\u097f]+){0,1}"),
    re.compile(r"(?:मेरा नाम|नाम\s*:)\s*[\u0900-\u097f]+(?:\s+(?!है|और)[\u0900-\u097f]+){0,2}"),
    re.compile(r"(?:جناب|محترمہ|محمد|ڈاکٹر|سید)\s+[\u0600-\u06ff]+(?:\s+[\u0600-\u06ff]+){0,1}"),
    re.compile(r"(?:میرا نام|نام\s*:)\s*[\u0600-\u06ff]+(?:\s+(?!ہے|اور)[\u0600-\u06ff]+){0,2}"),
]
KEEP = {"State", "Union", "Court", "Act", "Bank", "India", "Section", "Government", "Limited", "Ltd", "Company", "The", "This", "Consumer", "Supreme", "High", "District", "Police"}


def redact(text: str, names: list[str] | None = None) -> tuple[str, dict[str, int]]:
    """Returns the hidden text and how many of each kind were hidden. `names` are extra words to hide."""
    count: dict[str, int] = {}

    def put(kind):
        def go(m):
            count[kind] = count.get(kind, 0) + 1
            return f"[{kind}]"
        return go

    for n in sorted({x.strip() for x in names or [] if len(x.strip()) > 2}, key=len, reverse=True):
        text = re.sub(rf"(?<!\w){re.escape(n)}(?!\w)", put("NAME"), text, flags=re.I)
    for kind, rx in RULES:
        text = rx.sub(put(kind), text)
    found: set[str] = set()

    def name(m):
        words = [w for w in re.findall(r"[A-Z][a-zA-Z']+", m[0]) if w not in KEEP]
        if m[0].isascii() and not words:
            return m[0]
        found.update(w for w in words if len(w) > 3 and w not in ("Shri", "Smt", "Advocate", "Kumari", "Miss", "Mohd", "Master", "Prof", "Name", "Resident", "Tenant", "Landlord", "Between", "Employee", "Employer", "Residing", "Daughter", "Wife"))
        count["NAME"] = count.get("NAME", 0) + 1
        lead = re.match(r"(?i)(s/o|d/o|w/o|c/o|son of|daughter of|wife of|resident of|residing at|my name is|i am|i,|name\s*[:\-]|between|tenant\s*[:\-]|landlord\s*[:\-]|employee\s*[:\-]|employer\s*[:\-]|मेरा नाम|नाम\s*:|میرا نام|نام\s*:)\s*", m[0])
        return (lead[0].strip() + " " if lead else "") + "[NAME]"

    for rx in NAME_RULES:
        text = rx.sub(name, text)
    for w in found:  # the same name later in the text, without a title
        text = re.sub(rf"\b{re.escape(w)}\b", "[NAME]", text)
    return re.sub(r"\[NAME\](?:[ .]+\[NAME\])+", "[NAME]", text), count
