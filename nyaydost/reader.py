"""Reads a paper (PDF, Word or text), points out dates, money and risky clauses, compares two agreements
and checks whether a notice looks real. Rules only: nothing leaves this server, and files are never stored."""

from __future__ import annotations

import io
import re
import zipfile
from difflib import SequenceMatcher

MAX_BYTES = 8 * 1024 * 1024
MAX_PAGES = 60
MAX_CHARS = 150_000


class Unreadable(Exception):
    """key is an error message key in web.ERRORS"""

    def __init__(self, key: str):
        super().__init__(key)
        self.key = key


def pdf_pages(raw: bytes, limit: int = MAX_PAGES) -> list[str]:
    import pypdfium2 as pdfium

    try:
        doc = pdfium.PdfDocument(raw)
    except Exception as exc:  # noqa: BLE001 - damaged or locked file
        raise Unreadable("err_locked" if "assword" in str(exc) else "err_file") from exc
    out = []
    try:
        for i in range(min(len(doc), limit)):
            page = doc[i]
            tp = page.get_textpage()
            out.append(tp.get_text_range().replace("\r", "").replace("\ufffe", "").replace("\x02", ""))
            tp.close()
            page.close()
    finally:
        doc.close()
    return out


def read(name: str, raw: bytes) -> str:
    if len(raw) > MAX_BYTES:
        raise Unreadable("err_big")
    low = name.lower()
    if raw[:5] == b"%PDF-":
        text = "\n".join(pdf_pages(raw))
        if len(re.sub(r"\s", "", text)) < 40:
            raise Unreadable("err_scan")
    elif low.endswith(".docx") and raw[:2] == b"PK":
        from docx import Document

        try:
            if sum(i.file_size for i in zipfile.ZipFile(io.BytesIO(raw)).infolist()) > 60 * 1024 * 1024:
                raise Unreadable("err_big")
            d = Document(io.BytesIO(raw))
        except Unreadable:
            raise
        except Exception as exc:  # noqa: BLE001 - not a real Word file
            raise Unreadable("err_file") from exc
        text = "\n".join([p.text for p in d.paragraphs] + [c.text for t in d.tables for r in t.rows for c in r.cells])
    elif low.endswith((".txt", ".md", ".text")):
        text = raw.decode("utf-8", "replace")
    elif low.endswith((".jpg", ".jpeg", ".png", ".webp", ".heic")):
        raise Unreadable("err_photo")
    else:
        raise Unreadable("err_type")
    if len(text.strip()) < 40:
        raise Unreadable("err_scan")
    return text[:MAX_CHARS]


# ------------------------------------------------------------------ what kind of paper
KINDS = [
    ("rent", ("Rent or lease agreement", "किराया या लीज़ क़रार", "کرایہ یا لیز معاہدہ"), r"rent agreement|leave and licen[sc]e|lessor|lessee|tenancy|landlord|monthly rent|किराया|किरायेदार|کرایہ", "eviction"),
    ("job", ("Job offer or employment contract", "नौकरी का क़रार", "نوکری کا معاہدہ"), r"employment agreement|offer letter|appointment letter|probation|employee|employer|salary|ctc\b|नियुक्ति|वेतन|تقرری|تنخواہ", "fired"),
    ("loan", ("Loan agreement", "क़र्ज़ का क़रार", "قرض کا معاہدہ"), r"loan agreement|borrower|lender|\bemi\b|rate of interest|sanction letter|hypothecat|ऋण|उधारकर्ता|قرض", "recovery"),
    ("summons", ("Court summons or notice", "अदालत का समन या नोटिस", "عدالت کا سمن یا نوٹس"), r"summons|in the court of|hon'?ble court|you are hereby (?:directed|summoned)|cause list|case no|न्यायालय|समन|عدالت|سمن", "police_notice"),
    ("police", ("Police notice", "पुलिस नोटिस", "پولیس نوٹس"), r"police station|investigating officer|section 35\(3\)|41a|\bfir no|थाना|تھانہ", "police_notice"),
    ("legal_notice", ("Legal notice", "क़ानूनी नोटिस", "قانونی نوٹس"), r"legal notice|under instructions from my client|my client|advocate|क़ानूनी नोटिस|कानूनी नोटिस|विधिक नोटिस|قانونی نوٹس", "consumer"),
    ("sale", ("Sale or property agreement", "बिक्री या संपत्ति क़रार", "فروخت یا جائیداد معاہدہ"), r"agreement for sale|sale deed|allottee|promoter|carpet area|vendor|vendee|बिक्री|विक्रय|فروخت", "builder"),
    ("service", ("Service or business contract", "सेवा या कारोबार का क़रार", "سروس یا کاروبار کا معاہدہ"), r"service agreement|statement of work|consultant|confidential information|intellectual property|terms of service|non-disclosure", "consumer"),
]


def kind_of(text: str) -> tuple[str, tuple, str]:
    low = text[:40000].lower()
    best = max(KINDS, key=lambda k: len(re.findall(k[2], low)) * (3 if re.search(k[2], low[:900]) else 1))
    if len(re.findall(best[2], low)) == 0:
        return "other", ("Other paper", "अन्य काग़ज़", "دوسرا کاغذ"), ""
    return best[0], best[1], best[3]


# key, level (3 = take care, 2 = check, 1 = good to know), pattern, title, what it means
RISKS = [
    ("blank", 3, r"_{5,}|\.{12,}|(?:rs\.?|rupees|dated?)\s*_{2,}", ("Blank spaces", "ख़ाली जगहें", "خالی جگہیں"), ("Someone could fill these in later. Fill or cross out every blank before you sign.", "बाद में कोई इन्हें भर सकता है। हस्ताक्षर से पहले हर ख़ाली जगह भरिए या काटिए।", "بعد میں کوئی انہیں بھر سکتا ہے۔ دستخط سے پہلے ہر خالی جگہ بھریں یا کاٹیں۔")),
    ("sole", 3, r"sole (?:and absolute )?discretion|without assigning any reason|without any (?:prior )?notice|at any time without", ("One side can decide alone", "एक पक्ष अकेले फ़ैसला कर सकता है", "ایک فریق اکیلے فیصلہ کر سکتا ہے"), ("The other side can act without a reason or notice. Ask for the same right for you, or a notice period.", "सामने वाला बिना कारण या नोटिस के क़दम उठा सकता है। अपने लिए भी वही हक़ या नोटिस अवधि माँगिए।", "سامنے والا بغیر وجہ یا نوٹس کے قدم اٹھا سکتا ہے۔ اپنے لیے بھی وہی حق یا نوٹس مدت مانگیں۔")),
    ("forfeit", 3, r"forfeit|non[- ]?refundable|shall not be refund|no refund|ज़ब्त|जब्त|वापस नहीं|ضبط", ("Your money may not come back", "आपका पैसा शायद वापस न मिले", "آپ کا پیسہ شاید واپس نہ ملے"), ("Check when money is kept, and how much. Keeping far more than the real loss can be challenged.", "देखिए पैसा कब और कितना रखा जाएगा। असली नुक़सान से बहुत ज़्यादा रखना चुनौती योग्य है।", "دیکھیں پیسہ کب اور کتنا رکھا جائے گا۔ اصلی نقصان سے بہت زیادہ رکھنا چیلنج کیا جا سکتا ہے۔")),
    ("lockin", 2, r"lock[- ]?in|minimum (?:service|tenure|period) of|service bond|bond period|shall not (?:resign|leave|vacate) (?:before|within)", ("Lock-in or bond", "लॉक-इन या बॉन्ड", "لاک اِن یا بانڈ"), ("You may have to pay if you leave early. A job bond should only cover real training cost.", "जल्दी छोड़ने पर पैसा देना पड़ सकता है। नौकरी का बॉन्ड सिर्फ़ असली ट्रेनिंग ख़र्च तक होना चाहिए।", "جلدی چھوڑنے پر پیسہ دینا پڑ سکتا ہے۔ نوکری کا بانڈ صرف اصلی تربیت کے خرچ تک ہونا چاہیے۔")),
    ("penalty", 2, r"penalt(?:y|ies)|liquidated damages|late (?:fee|payment charge)|जुर्माना|दंड|جرمانہ", ("Penalty", "जुर्माना", "جرمانہ"), ("See how much, from which day, and whether the other side pays one too.", "देखिए कितना, किस दिन से, और क्या सामने वाला भी देगा।", "دیکھیں کتنا، کس دن سے، اور کیا سامنے والا بھی دے گا۔")),
    ("interest", 2, r"\b(?:1[89]|2\d|3\d|4\d)(?:\.\d+)?\s?%|(?:[2-9]|\d\d)(?:\.\d+)?\s?% (?:per month|p\.?m|monthly)|compound(?:ed)? interest", ("High interest", "ऊँचा ब्याज", "اونچا سود"), ("Work out the yearly rate. 3% a month is 36% a year.", "साल की दर निकालिए। 3% महीना यानी 36% साल।", "سال کی شرح نکالیں۔ 3% مہینہ یعنی 36% سال۔")),
    ("renew", 2, r"auto(?:matic(?:ally)?)?[- ]renew|deemed (?:to be )?(?:renewed|accepted)|renewed automatically", ("Renews by itself", "अपने-आप बढ़ जाता है", "خود بخود بڑھ جاتا ہے"), ("Write down the date by which you must say no.", "जिस तारीख़ तक मना करना है उसे लिख लीजिए।", "جس تاریخ تک منع کرنا ہے اسے لکھ لیں۔")),
    ("indemnity", 2, r"indemnif|hold harmless|keep .{0,40} indemnified", ("You promise to cover their losses", "उनका नुक़सान आप भरेंगे", "ان کا نقصان آپ بھریں گے"), ("Limit it to losses caused by your own fault, up to a fixed amount.", "इसे अपनी ग़लती से हुए नुक़सान और एक तय रक़म तक सीमित कराइए।", "اسے اپنی غلطی سے ہوئے نقصان اور ایک مقررہ رقم تک محدود کرائیں۔")),
    ("noliability", 2, r"shall not be (?:held )?(?:liable|responsible)|no liability|under no circumstances.{0,60}liable", ("They take no responsibility", "वे कोई ज़िम्मेदारी नहीं लेते", "وہ کوئی ذمہ داری نہیں لیتے"), ("A business cannot always escape its duty this way. Unfair terms can be challenged by consumers.", "कारोबार हमेशा ऐसे नहीं बच सकता। उपभोक्ता अनुचित शर्तों को चुनौती दे सकता है।", "کاروبار ہمیشہ ایسے نہیں بچ سکتا۔ صارف غیر منصفانہ شرطوں کو چیلنج کر سکتا ہے۔")),
    ("arbitration", 2, r"arbitrat", ("Private arbitration", "निजी मध्यस्थता (आर्बिट्रेशन)", "نجی ثالثی (آربٹریشن)"), ("Disputes go to a private judge, not first to a court. See the city, who chooses the arbitrator and who pays. A consumer can still go to the consumer commission.", "विवाद पहले अदालत नहीं, निजी निर्णायक के पास जाएगा। शहर, कौन चुनेगा और ख़र्च कौन देगा, देखिए। उपभोक्ता फिर भी उपभोक्ता आयोग जा सकता है।", "تنازع پہلے عدالت نہیں، نجی ثالث کے پاس جائے گا۔ شہر، کون چنے گا اور خرچ کون دے گا، دیکھیں۔ صارف پھر بھی صارف کمیشن جا سکتا ہے۔")),
    ("place", 1, r"exclusive jurisdiction|courts? (?:at|in|of) [A-Z][a-z]+ (?:alone )?shall have|subject to .{0,30}jurisdiction", ("Which city's court", "किस शहर की अदालत", "کس شہر کی عدالت"), ("A faraway court costs more. Ask for your own city.", "दूर की अदालत महँगी पड़ती है। अपना शहर माँगिए।", "دور کی عدالت مہنگی پڑتی ہے۔ اپنا شہر مانگیں۔")),
    ("noncompete", 2, r"non[- ]?compete|shall not (?:join|work for|engage).{0,60}(?:compet|similar business)", ("Cannot work for a competitor", "प्रतियोगी के यहाँ काम नहीं कर सकते", "حریف کے یہاں کام نہیں کر سکتے"), ("After the job ends, Indian courts mostly do not enforce this. Secrets are still protected.", "नौकरी के बाद भारतीय अदालतें इसे ज़्यादातर लागू नहीं करतीं। गोपनीय बातें फिर भी सुरक्षित रहती हैं।", "نوکری کے بعد ہندوستانی عدالتیں اسے زیادہ تر لاگو نہیں کرتیں۔ خفیہ باتیں پھر بھی محفوظ رہتی ہیں۔")),
    ("ip", 1, r"assigns? .{0,80}(?:intellectual property|copyright|inventions?)|work (?:made )?for hire", ("Your creations become theirs", "आपका बनाया काम उनका होगा", "آپ کا بنایا کام ان کا ہو گا"), ("Leave out what you made before or outside work.", "जो पहले या काम से बाहर बनाया, उसे अलग रखिए।", "جو پہلے یا کام سے باہر بنایا، اسے الگ رکھیں۔")),
    ("rise", 1, r"(?:increase|escalat|enhanc)[a-z]*.{0,40}\d+\s?%|\d+\s?%.{0,30}(?:increase|escalation|enhancement)", ("Price goes up", "क़ीमत बढ़ेगी", "قیمت بڑھے گی"), ("Check the percentage and how often.", "प्रतिशत और कितनी बार, देखिए।", "فیصد اور کتنی بار، دیکھیں۔")),
    ("data", 2, r"(?:access|share|disclose|use).{0,50}(?:contacts|photos|gallery|location|personal data|personal information)", ("Uses your personal data", "आपका निजी डेटा लेता है", "آپ کا ذاتی ڈیٹا لیتا ہے"), ("A lender has no need of your contacts or photos. Say no to what is not necessary.", "क़र्ज़ देने वाले को आपके संपर्क या फ़ोटो की ज़रूरत नहीं। जो ज़रूरी न हो उसे मना कीजिए।", "قرض دینے والے کو آپ کے رابطوں یا تصویروں کی ضرورت نہیں۔ جو ضروری نہ ہو اسے منع کریں۔")),
    ("guarantor", 3, r"guarantor|personal guarantee|jointly and severally|blank cheque|post[- ]?dated cheque|power of attorney", ("Guarantee, blank cheque or power of attorney", "गारंटी, ख़ाली चेक या मुख़्तारनामा", "ضمانت، خالی چیک یا مختار نامہ"), ("This can make you pay for others or give away control. Take advice before signing, and never give a blank cheque.", "इससे दूसरों का पैसा आपको देना पड़ सकता है या अधिकार जा सकता है। हस्ताक्षर से पहले सलाह लीजिए, ख़ाली चेक कभी मत दीजिए।", "اس سے دوسروں کا پیسہ آپ کو دینا پڑ سکتا ہے یا اختیار جا سکتا ہے۔ دستخط سے پہلے مشورہ لیں، خالی چیک کبھی نہ دیں۔")),
    ("notice", 1, r"notice period|\d+ (?:days|months?)'? (?:prior )?(?:written )?notice|नोटिस अवधि|نوٹس مدت", ("Notice period", "नोटिस अवधि", "نوٹس مدت"), ("Check it is the same for both sides.", "देखिए दोनों पक्षों के लिए बराबर है।", "دیکھیں دونوں فریقوں کے لیے برابر ہے۔")),
]
MONTHS = "jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec"
DATE_RX = re.compile(rf"\b\d{{1,2}}(?:st|nd|rd|th)?[ ./-](?:\d{{1,2}}|(?:{MONTHS})[a-z]*)[ .,/-]+(?:19|20)\d\d\b|\b(?:{MONTHS})[a-z]* \d{{1,2}},? (?:19|20)\d\d\b", re.I)
MONEY_RX = re.compile(r"(?:rs\.?|inr|₹|rupees|रुपये|रु\.?|روپے)\s?[\d,]{3,}(?:\.\d+)?(?:/-)?(?:\s?(?:lakhs?|crores?))?|\b[\d,]{4,}\s?(?:rupees|रुपये|روپے)", re.I)
LIMIT_RX = re.compile(r"within (?:a period of )?(?:\w+ \()?\d{1,3}\)? ?(?:working |calendar )?(?:days?|months?|hours?|weeks?)[^.;\n]{0,90}|\d{1,3} दिन(?:ों)? (?:के|में)[^।\n]{0,60}|\d{1,3} دن (?:کے|میں)[^۔\n]{0,60}", re.I)


def _uniq(xs, n: int) -> list[str]:
    return list(dict.fromkeys(re.sub(r"\s+", " ", x).strip() for x in xs))[:n]


def excerpt(text: str, start: int, end: int, pad: int = 110) -> str:
    a, b = max(0, start - pad), min(len(text), end + pad)
    s = re.sub(r"\s+", " ", text[a:b]).strip()
    return ("… " if a else "") + s + (" …" if b < len(text) else "")


def explain(text: str) -> dict:
    kind, title, guide = kind_of(text)
    risks = []
    for key, level, rx, name, meaning in RISKS:
        hits = list(re.finditer(rx, text, re.I))
        if hits:
            risks.append({"key": key, "level": level, "title": name, "meaning": meaning, "count": len(hits), "quote": excerpt(text, hits[0].start(), hits[0].end())})
    risks.sort(key=lambda r: -r["level"])
    return {"kind": kind, "title": title, "guide": guide, "words": len(text.split()), "dates": _uniq(DATE_RX.findall(text), 12), "money": _uniq(MONEY_RX.findall(text), 12), "limits": _uniq(LIMIT_RX.findall(text), 8), "risks": risks}


# ------------------------------------------------------------------ compare two agreements
def clauses(text: str) -> list[str]:
    parts = re.split(r"\n\s*\n|\n(?=\s*(?:\d{1,2}(?:\.\d{1,2})?[.)]|\([a-z]\)|[A-Z][A-Z ]{6,}$))", text)
    out = []
    for p in parts:
        p = re.sub(r"\s+", " ", p).strip()
        while len(p) > 900:  # very long blocks are cut at sentences
            k = p.rfind(". ", 0, 900)
            k = k + 1 if k > 200 else 900
            out.append(p[:k].strip())
            p = p[k:].strip()
        if len(p) > 12:
            out.append(p)
    return out[:400]


def _strip_no(c: str) -> str:
    return re.sub(r"^\(?\w{1,3}(?:\.\d+)?[.)]\s*", "", c).lower()


def words_diff(a: str, b: str) -> tuple[list[tuple[bool, str]], list[tuple[bool, str]]]:
    x, y = a.split(), b.split()
    left, right = [], []
    for op, i1, i2, j1, j2 in SequenceMatcher(None, x, y, autojunk=False).get_opcodes():
        if i2 > i1:
            left.append((op != "equal", " ".join(x[i1:i2])))
        if j2 > j1:
            right.append((op != "equal", " ".join(y[j1:j2])))
    return left, right


def compare(a: str, b: str) -> dict:
    x, y = clauses(a), clauses(b)
    kx, ky = [_strip_no(c) for c in x], [_strip_no(c) for c in y]
    used, changed, removed, same = set(), [], [], 0
    index = {k: j for j, k in reversed(list(enumerate(ky)))}
    pending = []
    for i, k in enumerate(kx):
        j = index.get(k)
        if j is not None and j not in used:
            used.add(j)
            same += 1
        else:
            pending.append(i)
    sets = [set(k.split()) for k in ky]
    for i in pending:
        s = set(kx[i].split())
        near = sorted((j for j in range(len(ky)) if j not in used), key=lambda j: -len(s & sets[j]) / max(1, len(s | sets[j])))[:4]
        best, ratio = None, 0.0
        for j in near:
            r = SequenceMatcher(None, kx[i].split(), ky[j].split(), autojunk=False).ratio()
            if r > ratio:
                best, ratio = j, r
        if best is not None and ratio >= 0.5:
            used.add(best)
            left, right = words_diff(x[i], y[best])
            changed.append({"old": left, "new": right, "nums": sorted(set(re.findall(r"\d[\d,.]*", y[best])) ^ set(re.findall(r"\d[\d,.]*", x[i])))})
        else:
            removed.append(x[i])
    added = [y[j] for j in range(len(y)) if j not in used]
    ra, rb = {r["key"]: r for r in explain(a)["risks"]}, {r["key"]: r for r in explain(b)["risks"]}
    return {"same": same, "changed": changed, "added": added, "removed": removed, "new_risks": [r for k, r in rb.items() if k not in ra], "gone_risks": [r for k, r in ra.items() if k not in rb]}


# ------------------------------------------------------------------ is this notice real?
# points > 0 speak for a fraud, < 0 for a normal paper
SIGNS = [
    (6, r"digital(?:ly)? arrest|house arrest|डिजिटल अरेस्ट|ڈیجیٹل اریسٹ|ڈیجیٹل گرفتاری", ("\"Digital arrest\" does not exist in Indian law.", "\"डिजिटल अरेस्ट\" भारतीय क़ानून में है ही नहीं।", "\"ڈیجیٹل اریسٹ\" ہندوستانی قانون میں ہے ہی نہیں۔")),
    (4, r"skype|video ?call|whatsapp video|stay on (?:the )?(?:call|line|camera)|वीडियो कॉल|ویڈیو کال", ("Police and courts do not question or hold people on a video call out of the blue.", "पुलिस और अदालत अचानक वीडियो कॉल पर पूछताछ या हिरासत नहीं करतीं।", "پولیس اور عدالت اچانک ویڈیو کال پر پوچھ گچھ یا حراست نہیں کرتیں۔")),
    (6, r"(?:safe|secret|supervision|rbi|verification) (?:bank )?account|transfer (?:all |your )?(?:the )?(?:money|funds|amount)|refundable after verification|सुरक्षित खाते|محفوظ کھاتے", ("Asks you to move money to a \"safe\" account. No agency does this.", "पैसा \"सुरक्षित\" खाते में डालने को कहता है। कोई एजेंसी ऐसा नहीं करती।", "پیسہ \"محفوظ\" کھاتے میں ڈالنے کو کہتا ہے۔ کوئی ایجنسی ایسا نہیں کرتی۔")),
    (4, r"\bupi\b|gpay|google pay|phonepe|paytm|gift card|crypto|usdt|scan (?:the |this )?qr", ("Wants payment by UPI, QR, gift card or crypto. Fines and fees are paid on government sites or at the court counter.", "UPI, QR, गिफ़्ट कार्ड या क्रिप्टो से पैसा माँगता है। जुर्माना और फ़ीस सरकारी साइट या अदालत के काउंटर पर दी जाती है।", "UPI، QR، گفٹ کارڈ یا کرپٹو سے پیسہ مانگتا ہے۔ جرمانہ اور فیس سرکاری سائٹ یا عدالت کے کاؤنٹر پر دی جاتی ہے۔")),
    (4, r"do not (?:tell|inform|share|disclose)|keep (?:this|it) (?:secret|confidential)|don'?t tell (?:anyone|your family)|किसी को (?:मत|न) बता|کسی کو (?:مت|نہ) بتا", ("Tells you to keep it secret from family or a lawyer.", "परिवार या वकील से छिपाने को कहता है।", "گھر والوں یا وکیل سے چھپانے کو کہتا ہے۔")),
    (3, r"within (?:\d{1,2}|one|two|few) hours?|immediately or|last warning|final warning|arrest(?:ed)? today|तुरंत गिरफ़्तार|तुरंत गिरफ्तार|فوراً گرفتار", ("Rushes you with hours, not days.", "दिन नहीं, घंटों का दबाव डालता है।", "دن نہیں، گھنٹوں کا دباؤ ڈالتا ہے۔")),
    (4, r"@(?:gmail|yahoo|outlook|hotmail|rediffmail|proton)\w*\.", ("Uses a free e-mail address. Government offices use gov.in or nic.in.", "मुफ़्त ई-मेल पते से है। सरकारी दफ़्तर gov.in या nic.in इस्तेमाल करते हैं।", "مفت ای میل پتے سے ہے۔ سرکاری دفتر gov.in یا nic.in استعمال کرتے ہیں۔")),
    (4, r"\.apk\b|install (?:the |this )?(?:app|software)|anydesk|teamviewer|bit\.ly|tinyurl|click (?:here|the link|below)", ("Asks you to open a link or install an app.", "लिंक खोलने या ऐप डालने को कहता है।", "لنک کھولنے یا ایپ ڈالنے کو کہتا ہے۔")),
    (3, r"parcel|fedex|courier|drugs? (?:found|in your)|money laundering|aadhaar .{0,40}(?:misuse|linked|used)|sim .{0,40}(?:block|disconnect)|पार्सल|پارسل", ("Uses a story common in fraud calls: a parcel, drugs, Aadhaar misuse or money laundering.", "ठगी की आम कहानी है: पार्सल, नशा, आधार का ग़लत इस्तेमाल या मनी लॉन्ड्रिंग।", "فراڈ کی عام کہانی ہے: پارسل، نشہ، آدھار کا غلط استعمال یا منی لانڈرنگ۔")),
    (2, r"\b(?:cbi|ed|enforcement directorate|ncb|trai|interpol|cyber cell|narcotics|customs|rbi)\b", ("Uses the name of a big agency. That alone proves nothing.", "बड़ी एजेंसी का नाम लेता है। सिर्फ़ इससे कुछ साबित नहीं होता।", "بڑی ایجنسی کا نام لیتا ہے۔ صرف اس سے کچھ ثابت نہیں ہوتا۔")),
    (2, r"received (?:on|via|by) whatsapp|sent (?:on|via|by) whatsapp|whatsapp", ("Came by WhatsApp. A police notice to appear must be handed over, not sent on WhatsApp or e-mail (Supreme Court, 2025).", "WhatsApp से आया। हाज़िर होने का पुलिस नोटिस हाथ में दिया जाना चाहिए, WhatsApp या ई-मेल से नहीं (सुप्रीम कोर्ट, 2025)।", "WhatsApp سے آیا۔ حاضر ہونے کا پولیس نوٹس ہاتھ میں دیا جانا چاہیے، WhatsApp یا ای میل سے نہیں (سپریم کورٹ، 2025)۔")),
    (-3, r"\b[A-Z]{4}\d{2}-?\d{6}-?\d{4}\b", ("Has a CNR number. Check it on ecourts.gov.in; it must show the same names and date.", "इसमें CNR नंबर है। ecourts.gov.in पर देखिए; नाम और तारीख़ मिलनी चाहिए।", "اس میں CNR نمبر ہے۔ ecourts.gov.in پر دیکھیں؛ نام اور تاریخ ملنی چاہیے۔")),
    (-1, r"(?:case|c\.?c\.?|suit|petition|complaint) no\.?\s*[:.]?\s*[\w/ -]*\d+ ?(?:/|of) ?20\d\d", ("Has a case number you can check with the court.", "केस नंबर है जिसे अदालत से जाँच सकते हैं।", "کیس نمبر ہے جسے عدالت سے جانچ سکتے ہیں۔")),
    (-1, r"registered post|speed post|\bRPAD\b|रजिस्टर्ड डाक|رجسٹرڈ ڈاک", ("Came by registered or speed post, as real notices often do.", "रजिस्टर्ड या स्पीड पोस्ट से आया, जैसे असली नोटिस अक्सर आते हैं।", "رجسٹرڈ یا اسپیڈ پوسٹ سے آیا، جیسے اصلی نوٹس اکثر آتے ہیں۔")),
    (-1, r"[\w.-]+@[\w.-]*(?:gov|nic)\.in|\b[\w-]+\.gov\.in", ("Mentions a gov.in address. Type it yourself; do not tap the link.", "gov.in पता है। ख़ुद टाइप कीजिए; लिंक मत दबाइए।", "gov.in پتہ ہے۔ خود ٹائپ کریں؛ لنک نہ دبائیں۔")),
]


def check_notice(text: str) -> dict:
    found = [(p, why) for p, rx, why in SIGNS if re.search(rx, text, re.I)]
    score = sum(p for p, _ in found)
    bad = [w for p, w in found if p > 0]
    good = [w for p, w in found if p < 0]
    level = "fraud" if score >= 6 else "doubt" if score >= 3 else "unknown"
    return {"level": level, "bad": bad, "good": good}
