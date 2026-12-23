"""Calculators: deadlines, consumer level and fee, gratuity, dues, RTI, cheque and default bail.

Every result carries the rule it uses. Dates are plain calendar dates; a court counts exact days, so the
pages tell people not to wait for the last day."""

from __future__ import annotations

import calendar
from datetime import date, timedelta


class BadInput(ValueError):
    pass


def add_months(d: date, n: int) -> date:
    y, m = divmod(d.year * 12 + d.month - 1 + n, 12)
    m += 1
    try:
        return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))
    except ValueError as exc:
        raise BadInput("date") from exc


def day(v, name: str = "date") -> date:
    try:
        d = date.fromisoformat(str(v))
    except ValueError as exc:
        raise BadInput(name) from exc
    if not 1950 <= d.year <= 2100:
        raise BadInput(name)
    return d


def num(v, name: str, low: float = 0, high: float = 1e12) -> float:
    try:
        x = float(str(v).replace(",", "").strip())
    except ValueError as exc:
        raise BadInput(name) from exc
    if not (x == x and low <= x <= high):
        raise BadInput(name)
    return x


# matter: (title, months or days, rule, starts from)
MATTERS: dict[str, tuple] = {
    "money": (("Money lent or unpaid price", "उधार या बक़ाया क़ीमत", "ادھار یا بقایا قیمت"), ("m", 36), "Limitation Act, 1963: Articles 14, 19 and 21", ("the loan was given or the goods delivered", "उधार दिया या सामान दिया", "ادھار دیا یا سامان دیا")),
    "contract": (("Broken contract, deposit not returned", "क़रार टूटा, जमा राशि नहीं मिली", "معاہدہ ٹوٹا، ڈپازٹ نہیں ملا"), ("m", 36), "Limitation Act, 1963: Article 55", ("the contract was broken", "क़रार टूटा", "معاہدہ ٹوٹا")),
    "rent": (("Unpaid rent", "बक़ाया किराया", "بقایا کرایہ"), ("m", 36), "Limitation Act, 1963: Article 52", ("the rent was due", "किराया देय था", "کرایہ واجب تھا")),
    "consumer": (("Consumer complaint", "उपभोक्ता शिकायत", "صارف شکایت"), ("m", 24), "Consumer Protection Act, 2019: section 69", ("the problem arose", "समस्या हुई", "مسئلہ ہوا")),
    "accident": (("Motor accident claim", "मोटर दुर्घटना दावा", "موٹر حادثہ دعویٰ"), ("m", 6), "Motor Vehicles Act, 1988: section 166(3). In November 2025 the Supreme Court told tribunals not to reject late claims while it examines this rule", ("the accident happened", "दुर्घटना हुई", "حادثہ ہوا")),
    "wages": (("Claim for unpaid wages", "बक़ाया वेतन का दावा", "بقایا تنخواہ کا دعویٰ"), ("m", 36), "Code on Wages, 2019: section 45", ("the wages were due", "वेतन देय था", "تنخواہ واجب تھی")),
    "posh": (("Complaint to the Internal Committee", "आंतरिक समिति को शिकायत", "اندرونی کمیٹی کو شکایت"), ("m", 3), "Sexual Harassment of Women at Workplace Act, 2013: section 9. The committee can allow up to 3 more months", ("the last incident happened", "आख़िरी घटना हुई", "آخری واقعہ ہوا")),
    "defamation": (("Money claim for defamation", "मानहानि का दीवानी दावा", "ہتکِ عزت کا دیوانی دعویٰ"), ("m", 12), "Limitation Act, 1963: Articles 75 and 76", ("it was published or said", "छपा या कहा गया", "چھپا یا کہا گیا")),
    "thrown_out": (("Thrown out without a court order", "बिना अदालती आदेश निकाला गया", "بغیر عدالتی حکم نکالا گیا"), ("m", 6), "Specific Relief Act, 1963: section 6", ("you were removed", "आपको निकाला गया", "آپ کو نکالا گیا")),
    "property": (("Getting back land or a house you own", "अपनी ज़मीन या मकान वापस पाना", "اپنی زمین یا مکان واپس پانا"), ("m", 144), "Limitation Act, 1963: Article 65", ("the other person's possession became against you", "दूसरे का क़ब्ज़ा आपके ख़िलाफ़ हुआ", "دوسرے کا قبضہ آپ کے خلاف ہوا")),
    "appeal90": (("Civil appeal to the High Court", "उच्च न्यायालय में दीवानी अपील", "ہائی کورٹ میں دیوانی اپیل"), ("d", 90), "Limitation Act, 1963: Article 116(a)", ("the decree", "डिक्री हुई", "ڈگری ہوئی")),
    "appeal30": (("Civil appeal to the District Court", "ज़िला अदालत में दीवानी अपील", "ضلع عدالت میں دیوانی اپیل"), ("d", 30), "Limitation Act, 1963: Article 116(b)", ("the decree", "डिक्री हुई", "ڈگری ہوئی")),
}


def deadline(matter: str, start, today: date) -> dict:
    if matter not in MATTERS:
        raise BadInput("matter")
    title, (unit, n), rule, frm = MATTERS[matter]
    s = day(start)
    end = add_months(s, n) if unit == "m" else s + timedelta(days=n)
    return {"title": title, "rule": rule, "from": frm, "start": s, "end": end, "left": (end - today).days}


# (up to this price paid, fee) for the commissions; the filing portal shows the final figure
FEES = [(500_000, 0), (1_000_000, 200), (2_000_000, 400), (5_000_000, 1000), (10_000_000, 2000), (20_000_000, 2500), (40_000_000, 3000), (60_000_000, 4000), (80_000_000, 5000), (100_000_000, 6000)]


def consumer(paid) -> dict:
    p = num(paid, "paid", 1)
    level = "district" if p <= 5_000_000 else "state" if p <= 20_000_000 else "national"
    return {"paid": p, "level": level, "fee": next((f for top, f in FEES if p <= top), 7500)}


def gratuity(wages, years, months, fixed: bool) -> dict:
    w, y, m = num(wages, "wages", 1, 1e8), int(num(years, "years", 0, 60)), int(num(months or 0, "months", 0, 11))
    eligible = (y >= 1) if fixed else y >= 5
    counted = y + (1 if m > 6 else 0)
    if fixed:
        amount = w * 15 / 26 * (y + m / 12)
    else:
        amount = w * 15 / 26 * counted
    return {"wages": w, "years": y, "months": m, "fixed": fixed, "eligible": eligible, "counted": counted, "amount": round(min(amount, 2_000_000)), "capped": amount > 2_000_000}


def next_working(d: date, n: int) -> date:
    """n working days after d, leaving out Sundays (public holidays are not known here)."""
    while n:
        d += timedelta(days=1)
        if d.weekday() != 6:
            n -= 1
    return d


def dues(wages, last_day, notice_days, served_days, leave_days, unpaid_days) -> dict:
    w, end = num(wages, "wages", 1, 1e8), day(last_day, "last_day")
    nd, sd = num(notice_days or 0, "notice_days", 0, 365), num(served_days or 0, "served_days", 0, 365)
    ld, ud = num(leave_days or 0, "leave_days", 0, 400), num(unpaid_days or 0, "unpaid_days", 0, 1000)
    short = max(0, nd - sd)
    notice, leave, unpaid = w / 30 * short, w / 26 * ld, w / 30 * ud
    return {"notice": round(notice), "leave": round(leave), "unpaid": round(unpaid), "total": round(notice + leave + unpaid), "by": next_working(end, 2), "short": short}


def rti(filed, urgent: bool, transferred: bool, replied, today: date) -> dict:
    f = day(filed)
    due = f + timedelta(days=2 if urgent else 35 if transferred else 30)
    got = day(replied, "replied") if replied else None
    if got and got < f:
        raise BadInput("replied")
    base = got or due
    first = base + timedelta(days=30)
    return {"filed": f, "due": due, "first": first, "decide": first + timedelta(days=45), "second": first + timedelta(days=45 + 90), "late": not got and today > due, "got": got}


def cheque(cheque_date, memo_date, received) -> dict:
    c, m = day(cheque_date, "cheque_date"), day(memo_date, "memo_date")
    if m < c:
        raise BadInput("memo_date")
    valid = add_months(c, 3)
    notice = m + timedelta(days=30)
    out = {"valid_till": valid, "in_time": m <= valid + timedelta(days=5), "notice_by": notice}
    if received:
        r = day(received, "received")
        if r < m:
            raise BadInput("received")
        out |= {"pay_by": r + timedelta(days=15), "file_from": r + timedelta(days=16), "file_by": add_months(r + timedelta(days=15), 1)}
    return out


def bail(remand_date, serious: bool, today: date) -> dict:
    """Section 187(3) BNSS. The first day of remand is counted (Supreme Court, ED v. Kapil Wadhawan, 2023)."""
    r = day(remand_date)
    n = 90 if serious else 60
    return {"days": n, "last": r + timedelta(days=n - 1), "from": r + timedelta(days=n), "left": (r + timedelta(days=n) - today).days}
