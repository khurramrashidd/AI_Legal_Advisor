"""The law library: sections of the Acts, search in three languages, and old-to-new section numbers.

Texts: BNS, BNSS, BSA, Consumer Protection Act, Limitation Act (Schedule) from India Code, and the
Constitution from the Legislative Department. Old-to-new table: LegalUp (CC BY 4.0), from the NCRB tables."""

from __future__ import annotations

import gzip
import json
import re
import sqlite3
import threading
from functools import lru_cache

from . import DATA
from .guides import GUIDES

CREDIT_MAP = ("LegalUp, IPC to BNS section finder", "https://legalup.in/tools/ipc-to-bns-finder")
NAMES = {"BNS": ("Bharatiya Nyaya Sanhita, 2023", "भारतीय न्याय संहिता, 2023", "بھارتیہ نیائے سنہتا، 2023"), "BNSS": ("Bharatiya Nagarik Suraksha Sanhita, 2023", "भारतीय नागरिक सुरक्षा संहिता, 2023", "بھارتیہ ناگرک سرکشا سنہتا، 2023"),
         "BSA": ("Bharatiya Sakshya Adhiniyam, 2023", "भारतीय साक्ष्य अधिनियम, 2023", "بھارتیہ ساکشیہ ادھینیم، 2023"), "CPA": ("Consumer Protection Act, 2019", "उपभोक्ता संरक्षण अधिनियम, 2019", "صارفین کے تحفظ کا ایکٹ، 2019"),
         "COI": ("Constitution of India", "भारत का संविधान", "آئینِ ہند"), "LIM": ("Limitation Act, 1963 (Schedule)", "परिसीमा अधिनियम, 1963 (अनुसूची)", "قانونِ میعاد، 1963 (جدول)")}
ABOUT = {"BNS": ("Crimes and their punishments. It replaced the Indian Penal Code on 1 July 2024.", "अपराध और सज़ा। 1 जुलाई 2024 से भारतीय दंड संहिता की जगह।", "جرائم اور سزا۔ 1 جولائی 2024 سے تعزیراتِ ہند کی جگہ۔"),
         "BNSS": ("How police and courts work: FIR, arrest, bail, trial. It replaced the CrPC on 1 July 2024.", "पुलिस और अदालत का तरीक़ा: FIR, गिरफ़्तारी, ज़मानत, मुक़दमा। 1 जुलाई 2024 से CrPC की जगह।", "پولیس اور عدالت کا طریقہ: FIR، گرفتاری، ضمانت، مقدمہ۔ 1 جولائی 2024 سے CrPC کی جگہ۔"),
         "BSA": ("What counts as proof in court. It replaced the Evidence Act on 1 July 2024.", "अदालत में सबूत क्या माना जाएगा। 1 जुलाई 2024 से साक्ष्य अधिनियम की जगह।", "عدالت میں ثبوت کیا مانا جائے گا۔ 1 جولائی 2024 سے قانونِ شہادت کی جگہ۔"),
         "CPA": ("Rights of people who buy goods and services, and the consumer commissions.", "सामान और सेवा ख़रीदने वालों के अधिकार और उपभोक्ता आयोग।", "سامان اور سروس خریدنے والوں کے حقوق اور صارف کمیشن۔"),
         "COI": ("The highest law: fundamental rights, and how the country is governed.", "सबसे ऊँचा क़ानून: मौलिक अधिकार और देश कैसे चलता है।", "سب سے اونچا قانون: بنیادی حقوق اور ملک کیسے چلتا ہے۔"),
         "LIM": ("Time limits for going to civil court, by type of claim.", "दीवानी अदालत जाने की समय सीमा, दावे के प्रकार से।", "دیوانی عدالت جانے کی وقت کی حد، دعوے کی قسم سے۔")}
SHORT = {"BNS": "BNS", "BNSS": "BNSS", "BSA": "BSA", "CPA": "CPA", "COI": "Constitution", "LIM": "Limitation Act"}

# everyday words -> words of the Acts, so that plain questions find the right section
EVERYDAY = {
    "beat": "hurt", "beaten": "hurt", "beating": "hurt", "slap": "hurt assault", "slapped": "hurt assault", "hit": "hurt", "injury": "hurt", "injured": "hurt", "fracture": "grievous hurt", "kill": "murder", "killed": "murder", "killing": "murder", "steal": "theft", "stole": "theft", "stolen": "theft",
    "rob": "robbery", "robbed": "robbery", "chain": "snatching", "fraud": "cheating", "scam": "cheating", "cheated": "cheating", "fake": "forgery false document", "forged": "forgery", "impersonate": "personation", "impersonating": "personation", "threat": "criminal intimidation", "threaten": "criminal intimidation", "threatened": "criminal intimidation", "threatening": "criminal intimidation",
    "blackmail": "extortion", "ransom": "kidnapping ransom", "kidnap": "kidnapping", "kidnapped": "kidnapping", "abuse": "insult", "rumour": "defamation", "defame": "defamation", "insulted": "insult", "touching": "sexual harassment modesty", "touches": "sexual harassment modesty", "touched": "sexual harassment modesty", "molested": "modesty", "raped": "rape", "theives": "theft", "thief": "theft", "murdered": "murder", "stalker": "stalking", "follow": "stalking", "eve": "modesty", "teasing": "modesty", "bribe": "gratification", "dowry": "dowry cruelty", "bigamy": "marrying again",
    "bail": "bail", "warrantless": "without warrant", "lawyer": "advocate legal aid", "confession": "confession police", "whatsapp": "electronic record", "email": "electronic record", "chat": "admissibility electronic records", "recording": "admissibility electronic records", "cctv": "admissibility electronic records", "video": "admissibility electronic records", "screenshot": "admissibility electronic records", "refund": "consumer complaint", "defective": "defect goods", "ad": "misleading advertisement", "advertisement": "misleading advertisement",
    "loan": "money lent", "rent": "arrears rent", "speech": "freedom of speech", "religion": "freedom of religion", "privacy": "personal liberty", "school": "education", "vote": "suffrage", "equality": "equality before law", "mob": "unlawful assembly", "riot": "rioting", "trespass": "trespass", "negligence": "negligence", "drunk": "intoxication drunken", "suicide": "abetment suicide",
    "fir": "information cognizable", "chargesheet": "report police officer completion investigation", "seizure": "seize search", "search": "search", "handcuff": "handcuff", "maintenance": "maintenance wives children parents", "zero": "irrespective area", "child": "child", "acid": "acid", "voyeur": "voyeurism", "trafficking": "trafficking", "terror": "terrorist", "sedition": "sovereignty unity integrity",
    # Hindi and Urdu
    "हत्या": "murder", "क़त्ल": "murder", "कत्ल": "murder", "قتل": "murder", "चोरी": "theft", "چوری": "theft", "डकैती": "dacoity", "ڈکیتی": "dacoity", "लूट": "robbery", "لوٹ": "robbery", "ठगी": "cheating", "धोखा": "cheating", "धोखाधड़ी": "cheating", "دھوکہ": "cheating", "فراڈ": "cheating", "मारपीट": "hurt", "مارپیٹ": "hurt", "चोट": "hurt", "چوٹ": "hurt",
    "धमकी": "criminal intimidation", "دھمکی": "criminal intimidation", "अपहरण": "kidnapping", "اغوا": "kidnapping", "बलात्कार": "rape", "زیادتی": "rape", "छेड़छाड़": "modesty sexual harassment", "پیچھا": "stalking", "पीछा": "stalking", "मानहानि": "defamation", "ہتک": "defamation", "गिरफ़्तारी": "arrest", "गिरफ्तारी": "arrest", "گرفتاری": "arrest", "ज़मानत": "bail", "जमानत": "bail", "ضمانت": "bail",
    "सबूत": "evidence", "ثبوت": "evidence", "गवाह": "witness", "گواہ": "witness", "दहेज": "dowry cruelty", "جہیز": "dowry cruelty", "उपभोक्ता": "consumer", "صارف": "consumer", "शिक्षा": "education", "تعلیم": "education", "समानता": "equality", "برابری": "equality", "आज़ादी": "liberty", "آزادی": "liberty", "रिश्वत": "gratification", "رشوت": "gratification", "जालसाज़ी": "forgery", "جعلسازی": "forgery",
    "वसूली": "extortion", "भत्ता": "maintenance", "نفقہ": "maintenance", "तलाशी": "search", "تلاشی": "search", "लापरवाही": "negligence", "لاپروائی": "negligence", "तेज़ाब": "acid", "تیزاب": "acid", "अभिव्यक्ति": "freedom of speech", "इलेक्ट्रॉनिक": "electronic record",
}
STOP = set("a an the of to in on for by with and or is are was were be been my me i you your he she his her they them their it its this that what which who how when where can could should would will do does did not no if any about from at as have has had am we our us there someone somebody please tell law section act india indian case get got make take give want need help legal under against".split())
STOP |= set("मेरे मेरा मेरी मुझे मैं हम साथ हो गई गया गए है हैं था थी थे का की के को से में पर ने और या यह वह कि क्या कैसे कब कहाँ नहीं रहा रही रहे कर दिया दी करना किया अपना अपने मिला मिली मिल कोई किसी जा रहा खो".split())
STOP |= set("میرے میرا میری مجھے میں ہم ساتھ ہو گئی گیا گئے ہے ہیں تھا تھی تھے کا کی کے کو سے پر نے اور یا یہ وہ کہ کیا کیسے کب کہاں نہیں رہا رہی رہے کر دیا دی کرنا اپنا اپنے ملا ملی مل کوئی کسی جا کھو".split())
WEAK = {"report", "refuse", "seller", "status", "family", "موبائل", "bill", "company", "wife", "son", "वापस", "land", "boy", "photo", "واپس", "account", "मोबाइल", "time", "چوری", "house", "mother", "station", "office", "name", "daughter", "call", "bank", "file", "child", "कھाता", "online", "share", "husband", "girl", "brothers", "chori", "खाता", "complaint", "service", "appear", "card", "back", "money", "home", "lawyer", "document", "photos", "changed", "फोन", "bus", "phone", "documents", "بینک", "shop", "चोरी", "refused", "notice", "video", "land.", "bike", "medicine", "friend", "father", "loan", "right", "left", "लिए"}


# plain ideas -> the section that answers them. Patterns are everyday words in three languages.
DIRECT: list[tuple[str, list[tuple[str, str]]]] = [
    (r"\b(?:theft|thief|stole|stolen|steal)|चोरी|چوری", [("BNS", "303")]),
    (r"snatch|छीन|چھین", [("BNS", "304")]),
    (r"\b(?:anticipatory|before arrest)|अग्रिम|پیشگی", [("BNSS", "482")]),
    (r"\bbail\b|ज़मानत|जमानत|ज़मानत|ضمانت", [("BNSS", "480"), ("BNSS", "478"), ("BNSS", "482")]),
    (r"(?:woman|women|lady|girl|महिला|औरत|عورت).{0,40}(?:arrest|night|गिरफ|रात|گرفتار|رات)|arrest.{0,30}(?:woman|women|lady)", [("BNSS", "43")]),
    (r"lawyer.{0,40}(?:question|interrogat)|(?:question|interrogat)\w*.{0,40}lawyer", [("BNSS", "38")]),
    (r"24 hours|twenty.?four hours|how (?:long|soon).{0,40}(?:magistrate|custody|arrest)", [("BNSS", "58")]),
    (r"(?:time limit|how long|deadline|within|limitation|समय सीमा|وقت کی حد).{0,40}(?:consumer|उपभोक्ता|صارف)|consumer.{0,40}(?:time limit|limitation|deadline)", [("CPA", "69")]),
    (r"district commission|जिला आयोग|ज़िला आयोग", [("CPA", "34")]),
    (r"\b(?:stalk\w*|follow(?:s|ed|ing)? (?:me|her)|keeps following)|पीछा|پیچھا", [("BNS", "78")]),
    (r"defam|\blies about|false (?:things|rumou?rs?)|rumou?r|spoil\w* my (?:name|reputation)|मानहानि|बदनाम|ہتک|بدنام", [("BNS", "356")]),
    (r"(?:secret|hidden|record|video|camera|photo).{0,40}(?:chang\w+ cloth|bath|undress|naked|private)", [("BNS", "77")]),
    (r"(?:death|died|killed?).{0,30}(?:rash|negligen|driving|accident)|(?:rash|negligen)\w*.{0,30}(?:death|died)", [("BNS", "106")]),
    (r"burden|who has to prove|must prove|साबित करना|ثابت کرنا", [("BSA", "104"), ("BSA", "105")]),
    (r"dying declaration|मृत्युकालिक|मरने से पहले बयान", [("BSA", "26")]),
    (r"confess|क़बूल|कबूलनामा|اعتراف", [("BSA", "23"), ("BSA", "22")]),
    (r"(?:whatsapp|chat|screenshot|recording|cctv|email|electronic).{0,40}(?:evidence|proof|valid|court)|(?:evidence|proof).{0,40}(?:whatsapp|chat|screenshot|recording|cctv|email|electronic)", [("BSA", "63")]),
    (r"self.?defen[cs]e|private defen[cs]e|आत्मरक्षा|اپنے دفاع", [("BNS", "34"), ("BNS", "35"), ("BNS", "38")]),
    (r"\b(?:beat|beaten|beating|slap\w*|punch\w*|assault\w*|hit me)\b|मारपीट|مارپیٹ", [("BNS", "115"), ("BNS", "117")]),
    (r"(?:group|mob|people|men).{0,30}(?:beat|attack)", [("BNS", "189")]),
    (r"forg|fake (?:document|signature|certificate|degree)|जाली|جعلی دستاویز", [("BNS", "336"), ("BNS", "338")]),
    (r"(?:not|do not|don.t|refus\w*).{0,30}(?:care|look after|support).{0,40}|\bmaintenance\b|गुज़ारा|गुजारा|نفقہ", [("BNSS", "144")]),
    (r"search\w* (?:my|our|the|a) (?:house|home|room|shop|bag|car|phone)|(?:house|home) search|तलाशी|تلاشی", [("BNSS", "185"), ("BNSS", "103")]),
    (r"charge.?sheet|आरोप पत्र|چارج شیٹ|default bail", [("BNSS", "193"), ("BNSS", "187")]),
    (r"(?:child|minor|kid|boy|girl) .{0,30}(?:commit|punish|guilty|crime)|age of .{0,20}criminal", [("BNS", "20"), ("BNS", "21")]),
    (r"(?:record\w*|audio|call|phone).{0,40}(?:proof|evidence)", [("BSA", "63")]),
    (r"(?:police|custody|station|lock.?up).{0,60}(?:days|without court|without magistrate|not produced)", [("BNSS", "58"), ("COI", "22")]),
    (r"(?:my|your) (?:aadhaar|pan|id|name|identity|documents?).{0,40}(?:loan|misus|account|sim)|(?:loan|sim|account).{0,40}(?:my|your) (?:aadhaar|pan|id|name|identity|documents?)|identity theft", [("BNS", "319"), ("BNS", "318")]),
    (r"expired|adulterat|मिलावट|ملاوٹ", [("CPA", "2"), ("CPA", "35"), ("BNS", "275")]),
    (r"\bshop|\bseller|\bstore\b|\brefund|warranty|दुकानदार|دکاندار|\bonline order", [("CPA", "35"), ("CPA", "2")]),
    (r"(?:damag|broke|break|destroy|burn|stones?)\w*.{0,40}(?:car|bike|house|shop|phone|property|window|crop)", [("BNS", "324")]),
    (r"cheat|scam|\bfraud|\bduped|ठग|धोखा|فراڈ|دھوکہ|ٹھگ", [("BNS", "318")]),
    (r"false (?:case|complaint|fir)|झूठ[ाी] (?:केस|मुकदमा|शिकायत)|جھوٹ[اا] (?:کیس|مقدمہ)", [("BNS", "217"), ("BNS", "248"), ("BNSS", "528")]),
    (r"quash|cancel (?:the |an |my )?fir|fir रद्द", [("BNSS", "528")]),
    (r"\brape|बलात्कार|زیادتی", [("BNS", "63"), ("BNS", "64")]),
    (r"molest|eve.?teas|grop|छेड़|छेड़|چھیڑ", [("BNS", "74"), ("BNS", "79")]),
    (r"kidnap|abduct|अपहरण|اغوا", [("BNS", "137"), ("BNS", "138")]),
    (r"\brob(?:bed|bery)?\b|लूट|لوٹ", [("BNS", "309")]),
    (r"hit.?and.?run", [("BNS", "106"), ("BNS", "281")]),
    (r"rash|reckless|speeding|driv\w+ (?:fast|dangerously)", [("BNS", "281")]),
    (r"(?:hate|insult\w*|abus\w*).{0,40}(?:religion|caste|community)", [("BNS", "196"), ("BNS", "299")]),
    (r"noise|loud ?speaker|\bnuisance|garbage|drain|शोर|شور", [("BNS", "270"), ("BNSS", "152")]),
    (r"drunk|शराब पी|شراب پی", [("BNS", "355")]),
    (r"obscene|vulgar|अश्लील|فحش", [("BNS", "296"), ("BNS", "294")]),
    (r"section 144|curfew|prohibitory|धारा 144|دفعہ 144", [("BNSS", "163")]),
    (r"(?:witness|statement).{0,40}(?:called|police|home|station)|(?:called|summon\w*) .{0,30}(?:police|station)|थाने बुला|تھانے بلا", [("BNSS", "179"), ("BNSS", "35")]),
    (r"summons|समन|سمن", [("BNSS", "63"), ("BNSS", "64")]),
    (r"compensat.{0,40}(?:victim|crime)|victim.{0,40}compensat", [("BNSS", "396")]),
    (r"writ|high court.{0,30}(?:rights?|direct)", [("COI", "226"), ("COI", "32")]),
    (r"fundamental rights?|मौलिक अधिकार|بنیادی حق", [("COI", "32"), ("COI", "14"), ("COI", "21")]),
    (r"privacy|निजता|رازداری", [("COI", "21")]),
    (r"tenant.{0,60}(?:rent|vacate|leave)|recover.{0,20}rent", [("LIM", "52"), ("LIM", "67")]),
    (r"expert|handwriting|dna|forensic", [("BSA", "39")]),
    (r"found .{0,40}(?:wallet|phone|money|bag|purse)|keeps? .{0,20}found", [("BNS", "314")]),
    (r"(?:gave|entrust|trusted).{0,60}(?:not return|ran away|refus)|breach of trust|embezzl|misappropriat", [("BNS", "316")]),
    (r"(?:miss|jump|absent|not appear|did not go).{0,40}(?:court|hearing|bail)", [("BNSS", "491"), ("BNS", "269")]),
    (r"protest|assembl\w+ peace|\bspeech|\bexpress|प्रदर्शन|احتجاج", [("COI", "19")]),
    (r"disappear|vanish|took (?:the |my )?(?:money|advance)|ran away with|advance.{0,30}(?:left|gone)", [("BNS", "318"), ("BNS", "316")]),
    (r"not leaving|refus\w* to leave|occup\w+ (?:my|our)|कब्जा|क़ब्ज़ा|قبضہ|encroach", [("BNS", "329"), ("LIM", "65")]),
    (r"injur|hurt|घायल|زخمی", [("BNS", "115"), ("BNS", "125")]),
    (r"(?:edited|morphed|private|my) (?:photo|picture|video)", [("BNS", "356"), ("BNS", "77"), ("BNS", "79")]),
    (r"deduct|overcharg|electricity|coaching|\bfees\b|hotel|courier|airline|flight|\bgym\b", [("CPA", "35"), ("CPA", "2")]),
    (r"touch\w*|छू|چھو", [("BNS", "74"), ("BNS", "75")]),
    (r"husband|in.?laws|ससुराल|पति|شوہر|سسرال", [("BNS", "85")]),
    (r"daughter.{0,30}(?:share|property|right)|share.{0,30}(?:property|land)|हिस्सा|حصہ|अपने नाम", [("LIM", "110"), ("COI", "300A")]),
    (r"spit|infect\w*|spread\w* disease|quarantine", [("BNS", "271"), ("BNS", "272")]),
    (r"\bgovernor", [("COI", "155"), ("COI", "153")]),
    (r"(?:law|act).{0,30}(?:against|violat\w*|break\w*).{0,20}fundamental|unconstitutional", [("COI", "13")]),
    (r"grab\w*.{0,30}(?:purse|bag|phone|chain)", [("BNS", "304")]),
    (r"fake news|rumou?rs? (?:that|to)", [("BNS", "353")]),
    (r"signature", [("BNS", "336"), ("BNS", "338")]),
    (r"(?:police|officer).{0,40}(?:took|seiz|kept).{0,30}(?:phone|vehicle|car|bike|laptop)", [("BNSS", "106"), ("BNSS", "503")]),
    (r"(?:refuse to|must i|have to|do i need to) answer|remain silent|stay silent|against myself", [("COI", "20"), ("BNSS", "180")]),
    (r"pretend\w* to be", [("BNS", "319")]),
    (r"(?:तोड़|तोड|जला|توڑ|جلا)", [("BNS", "324")]),
    (r"धमका|دھمکا", [("BNS", "351")]),
    (r"\bappeal.{0,30}(?:time|days|decree)|time.{0,20}appeal", [("LIM", "116")]),
    (r"digital arrest|fake (?:police|officer|cbi)|pretend\w* to be (?:a )?(?:police|officer)", [("BNS", "204"), ("BNS", "319")]),
    (r"blackmail|extort|ब्लैकमेल|بلیک میل", [("BNS", "308")]),
    (r"threat|धमकी|دھمکی", [("BNS", "351")]),
    (r"\bmurder|हत्या|क़त्ल|कत्ल|قتل", [("BNS", "103")]),
    (r"suicide.{0,30}(?:push|driv|abet|forc)|(?:push|driv|abet|forc)\w*.{0,30}suicide", [("BNS", "108")]),
    (r"trespass|enter\w* my (?:house|home|land)|घर में घुस|گھر میں گھس", [("BNS", "329")]),
    (r"second marriage|second wife|marr\w+ again|bigamy|दूसरी शादी|دوسری شادی", [("BNS", "82")]),
]


class Library:
    def __init__(self) -> None:
        with gzip.open(DATA / "law.json.gz", "rt", encoding="utf-8") as f:
            d = json.load(f)
        self.acts = d["acts"]
        self.map = d["map"]
        self.offences = d["offences"]
        self.order: dict[str, list[str]] = {}
        self.sec: dict[tuple[str, str], dict] = {}
        self._lock = threading.Lock()
        self.db = sqlite3.connect(":memory:", check_same_thread=False)
        self.db.execute("CREATE VIRTUAL TABLE s USING fts5(act UNINDEXED, no UNINDEXED, title, body, tokenize='porter unicode61')")
        for a, n, t, c, x in d["sections"]:
            self.order.setdefault(a, []).append(n)
            self.sec[(a, n)] = {"act": a, "no": n, "title": t, "chapter": c, "text": x}
            self.db.execute("INSERT INTO s VALUES (?,?,?,?)", (a, n, t, x))

    def get(self, act: str, no: str) -> dict | None:
        return self.sec.get((act.upper(), no.upper()))

    def neighbours(self, act: str, no: str) -> tuple[str | None, str | None]:
        o = self.order[act]
        i = o.index(no)
        return (o[i - 1] if i else None), (o[i + 1] if i + 1 < len(o) else None)

    def search(self, q: str, limit: int = 12, act: str = "") -> list[dict]:
        direct = self.by_number(q) + self.by_idea(q)
        words = tokens(q)
        if not words:
            return direct[:limit]
        plain = list(dict.fromkeys(w for w in words))
        more = list(dict.fromkeys(x for w in words for x in EVERYDAY.get(w, "").split()))
        terms = [w for w in plain if re.search(r"[a-z0-9]", w)] + more
        if not terms:
            return direct[:limit]
        expr = " OR ".join('"{}"'.format(t.replace('"', "")) for t in dict.fromkeys(terms))
        sql = "SELECT act, no, bm25(s, 0, 0, 8.0, 1.0) AS r FROM s WHERE s MATCH ?" + (" AND act = ?" if act else "") + " ORDER BY r LIMIT ?"
        with self._lock:
            rows = self.db.execute(sql, (expr, act, limit * 3) if act else (expr, limit * 3)).fetchall()
        want = set(terms)
        timely = bool(want & {"limitation", "limit", "time", "years", "suit", "recover", "deadline"})
        scored = []
        for a, n, r in rows:
            t = set(re.findall(r"[a-z]+", self.sec[(a, n)]["title"].lower()))
            hit = sum(1 for w in want if w in t or w + "s" in t or w.rstrip("s") in t)
            scored.append((r * (1 + 0.6 * hit) - (3 * hit / max(3, len(t))), a, n))
            if a == "LIM" and not timely:
                scored[-1] = (scored[-1][0] * 0.45, a, n)
        scored.sort()
        found = direct + [self.sec[(a, n)] for _, a, n in scored]
        return list({(x["act"], x["no"]): x for x in found}.values())[:limit]

    def by_idea(self, q: str) -> list[dict]:
        ql, out = q.lower(), []
        for rx, refs in DIRECT:
            if re.search(rx, ql):
                out += [self.sec[r] for r in refs if r in self.sec]
        return out

    def by_number(self, q: str) -> list[dict]:
        """'section 303 bns', 'article 21', 'ipc 420'"""
        ql = q.lower()
        out = []
        for m in re.finditer(r"\b(\d{1,3}[a-z]{0,2})(?:\(\w+\))*\b", ql):
            no = m[1].upper()
            if re.search(r"\bipc\b|penal code|भादंसं|आईपीसी", ql):
                out += [self.get("BNS", re.match(r"\d+[A-Z]*", x)[0]) for x in self.new_of("IPC", no)]
            elif "crpc" in ql:
                out += [self.get("BNSS", re.match(r"\d+[A-Z]*", x)[0]) for x in self.new_of("CRPC", no)]
            elif "evidence act" in ql:
                out += [self.get("BSA", re.match(r"\d+[A-Z]*", x)[0]) for x in self.new_of("IEA", no)]
            elif re.search(r"\barticle\b|\bart\b|अनुच्छेद|آرٹیکل|constitution", ql):
                out.append(self.get("COI", no))
            elif "bnss" in ql:
                out.append(self.get("BNSS", no))
            elif re.search(r"\bbns\b", ql):
                out.append(self.get("BNS", no))
            elif re.search(r"\bbsa\b|sakshya", ql):
                out.append(self.get("BSA", no))
            elif re.search(r"\bcpa\b|consumer", ql) and re.search(r"section|धारा|دفعہ", ql):
                out.append(self.get("CPA", no))
        return [x for x in out if x]

    def new_of(self, code: str, old: str) -> list[str]:
        old = old.upper().replace(" ", "")
        rows = [r for r in self.map[code][2] if str(r[0]).upper().replace(" ", "") == old]
        nums: list[str] = []
        for r in rows:
            nums += [x for x in re.findall(r"\d+[A-Z]*(?:\(\w+\))*", str(r[1]))]
        return list(dict.fromkeys(nums))

    def convert(self, code: str, q: str, back: bool = False) -> list[dict]:
        """Rows of the old-to-new table for a number or a word."""
        old_name, new_act, rows = self.map[code]
        q = q.strip().upper().replace("SECTION", "").strip()
        num = re.fullmatch(r"(\d+)\s*([A-Z]{0,2})(\(\w+\))*", q)
        out = []
        for old, new, subject in ((r[0], r[1], r[2]) for r in rows):
            if num:
                key = (num[1] + num[2])
                hit = re.search(rf"(?<![\dA-Z]){re.escape(key)}(?![\dA-Z])", str(new).upper()) if back else re.match(rf"{re.escape(key)}(?![\dA-Z])", str(old).upper())
            else:
                hit = len(q) > 2 and q in str(subject).upper()
            if hit:
                nums = [x for x in re.findall(r"\d+[A-Z]*", re.sub(r"\([^)]*\)", "", str(new))) if (new_act, x) in self.sec]
                out.append({"old": f"{old_name} {old}", "new": str(new), "act": new_act, "nums": list(dict.fromkeys(nums)), "subject": subject})
        return out[:40]

    def convert_rows(self, code: str) -> list[dict]:
        old_name, new_act, rows = self.map[code]
        out = []
        for old, new, subject in ((r[0], r[1], r[2]) for r in rows):
            nums = list(dict.fromkeys(x for x in re.findall(r"\d+[A-Z]*", re.sub(r"\([^)]*\)", "", str(new))) if (new_act, x) in self.sec))
            out.append({"old": f"{old_name} {old}", "new": str(new), "act": new_act, "nums": nums, "subject": subject})
        return out

    def olds(self, act: str, no: str) -> list[str]:
        """Old sections that became this one."""
        out = []
        for _, (old_name, new_act, rows) in self.map.items():
            if new_act == act:
                out += [f"{old_name} {r[0]}" for r in rows if no in re.findall(r"(?<![\d(])\d+[A-Z]*", re.sub(r"\([^)]*\)", "", str(r[1])))]
        return list(dict.fromkeys(out))[:8]

    def offence(self, no: str) -> list[tuple[str, bool, bool, str]]:
        return [(k, *v) for k, v in self.offences.items() if re.match(r"\d+[A-Z]*", k)[0] == no]


@lru_cache(maxsize=1)
def library() -> Library:
    return Library()


def tokens(q: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+|[\u0900-\u097f]+|[\u0600-\u06ff]+", q.lower().replace("'s", "")) if w not in STOP and len(w) > 1][:40]


def _norm(w: str) -> str:
    w = w.replace("\u093c", "")  # Hindi dot below: क़ and क are typed both ways
    for a, b in (("क़", "क"), ("ख़", "ख"), ("ग़", "ग"), ("ज़", "ज"), ("ड़", "ड"), ("ढ़", "ढ"), ("फ़", "फ"), ("ي", "ی"), ("ك", "ک")):
        w = w.replace(a, b)
    return w


@lru_cache(maxsize=1)
def _topic_words() -> dict[str, dict[str, float]]:
    """Word weights for each guide; words shared by many guides count less."""
    raw: dict[str, set[str]] = {}
    for g in GUIDES.values():
        raw[g["key"]] = {_norm(w) for w in tokens(g["words"])} | {_norm(w) for t in g["title"] for w in tokens(t)}
    df: dict[str, int] = {}
    for ws in raw.values():
        for w in ws:
            df[w] = df.get(w, 0) + 1
    strong = {k: {_norm(w) for w in tokens(GUIDES[k]["words"])} for k in raw}
    return {k: {w: (0.8 if w in WEAK else 2.0 if w in strong[k] else 0.9) / df[w] ** 0.7 for w in ws} for k, ws in raw.items()}


def topics(q: str, limit: int = 3) -> list[tuple[str, float]]:
    """Which guides fit this question, best first, with a score."""
    words = {_norm(w) for w in tokens(q)}
    words |= {w[:-1] for w in words if w.isascii() and w.endswith("s") and len(w) > 4}
    out = []
    for k, ws in _topic_words().items():
        score = sum(ws[w] for w in words if w in ws)
        if score >= 1.0:
            out.append((k, round(score, 2)))
    return sorted(out, key=lambda x: -x[1])[:limit]


# changes that the printed text does not show
SPECIAL: dict[tuple[str, str], tuple[str, str, str]] = {
    ("BNS", "106"): ("Sub-section (2), on drivers who leave without telling the police, was kept out when this law started on 1 July 2024. Check whether it has been brought into force.", "उपधारा (2), जो पुलिस को बताए बिना भागने वाले चालकों पर है, 1 जुलाई 2024 को लागू नहीं की गई थी। देखिए कि अब लागू हुई है या नहीं।", "ذیلی دفعہ (2)، جو پولیس کو بتائے بغیر بھاگنے والے ڈرائیوروں پر ہے، 1 جولائی 2024 کو لاگو نہیں کی گئی تھی۔ دیکھیں کہ اب لاگو ہوئی ہے یا نہیں۔"),
    ("CPA", "34"): ("The limit is lower today: rules made in December 2021 set it at 50 lakh rupees for the District Commission.", "आज सीमा कम है: दिसंबर 2021 के नियमों से ज़िला आयोग की सीमा 50 लाख रुपये है।", "آج حد کم ہے: دسمبر 2021 کے قواعد سے ضلع کمیشن کی حد 50 لاکھ روپے ہے۔"),
    ("CPA", "47"): ("The limits are different today: rules made in December 2021 set them at above 50 lakh and up to 2 crore rupees for the State Commission.", "आज सीमा अलग है: दिसंबर 2021 के नियमों से राज्य आयोग 50 लाख से ऊपर और 2 करोड़ रुपये तक के मामले सुनता है।", "آج حد الگ ہے: دسمبر 2021 کے قواعد سے ریاستی کمیشن 50 لاکھ سے اوپر اور 2 کروڑ روپے تک کے معاملے سنتا ہے۔"),
    ("CPA", "58"): ("The limit is different today: rules made in December 2021 set it at above 2 crore rupees for the National Commission.", "आज सीमा अलग है: दिसंबर 2021 के नियमों से राष्ट्रीय आयोग 2 करोड़ रुपये से ऊपर के मामले सुनता है।", "آج حد الگ ہے: دسمبر 2021 کے قواعد سے قومی کمیشن 2 کروڑ روپے سے اوپر کے معاملے سنتا ہے۔"),
}
YEARS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "ten": 10, "twelve": 12, "fourteen": 14, "twenty": 20}


def notes(s: dict) -> list[tuple[str, str, str]]:
    """Our own reading help for a section, in three languages: what it is, how strict it is, how to read it."""
    t, act = s["text"], s["act"]
    out: list[tuple[str, str, str]] = [SPECIAL[(act, s["no"])]] if (act, s["no"]) in SPECIAL else []
    if act == "BNS":
        yrs = [YEARS[y] for y in re.findall(r"extend to (\w+) years", t) if y in YEARS] + [YEARS[y] for y in re.findall(r"not be less than (\w+) years", t) if y in YEARS]
        least = [YEARS[y] for y in re.findall(r"not be less than (\w+) years", t) if y in YEARS]
        if "punished with death" in t or "with death" in t:
            out.append(("The highest punishment here is death.", "यहाँ सबसे बड़ी सज़ा मृत्युदंड है।", "یہاں سب سے بڑی سزا موت ہے۔"))
        elif "imprisonment for life" in t:
            out.append(("The highest punishment here is imprisonment for life.", "यहाँ सबसे बड़ी सज़ा आजीवन कारावास है।", "یہاں سب سے بڑی سزا عمر قید ہے۔"))
        elif yrs:
            n = max(yrs)
            out.append((f"The longest prison term named here is {n} years.", f"यहाँ लिखी सबसे लंबी क़ैद {n} साल है।", f"یہاں لکھی سب سے لمبی قید {n} سال ہے۔"))
        if least:
            out.append((f"There is a minimum term: {min(least)} years.", f"न्यूनतम सज़ा तय है: {min(least)} साल।", f"کم از کم سزا مقرر ہے: {min(least)} سال۔"))
        if "community service" in t:
            out.append(("Community service is possible instead of prison in some cases.", "कुछ मामलों में जेल की जगह सामुदायिक सेवा हो सकती है।", "کچھ معاملوں میں جیل کی جگہ سماجی خدمت ہو سکتی ہے۔"))
    if act == "BNSS" and re.search(r"twenty-four hours|sixty days|ninety days|within (?:\w+ ){1,3}days", t):
        out.append(("This section sets a time limit. Read the number of hours or days carefully.", "इस धारा में समय सीमा है। घंटे या दिन ध्यान से पढ़िए।", "اس دفعہ میں وقت کی حد ہے۔ گھنٹے یا دن دھیان سے پڑھیں۔"))
    subs = len(re.findall(r"(?m)^\(\d+\)", t))
    if subs > 1:
        out.append((f"It has {subs} numbered parts. Each part can be a separate rule.", f"इसके {subs} क्रमांकित भाग हैं। हर भाग अलग नियम हो सकता है।", f"اس کے {subs} نمبر والے حصے ہیں۔ ہر حصہ الگ اصول ہو سکتا ہے۔"))
    if re.search(r"(?m)^Provided|Provided that", t):
        out.append(("\"Provided that\" starts an exception to the rule before it.", "\"Provided that\" से पहले वाले नियम का अपवाद शुरू होता है।", "\"Provided that\" سے پہلے والے اصول کا استثنا شروع ہوتا ہے۔"))
    if "Illustration" in t:
        out.append(("The illustrations are examples written into the law itself.", "Illustration क़ानून में ही लिखे उदाहरण हैं।", "Illustration قانون میں ہی لکھی مثالیں ہیں۔"))
    if re.search(r"(?m)^Exception", t):
        out.append(("The exceptions say when this section does not apply.", "Exception बताते हैं कि यह धारा कब लागू नहीं होती।", "Exception بتاتے ہیں کہ یہ دفعہ کب لاگو نہیں ہوتی۔"))
    if act == "LIM":
        out.append(("Count from the day in the last line. A signed written admission before the time ends starts a new period (section 18).", "आख़िरी पंक्ति वाले दिन से गिनिए। समय ख़त्म होने से पहले हस्ताक्षर की हुई लिखित स्वीकृति से नई अवधि शुरू होती है (धारा 18)।", "آخری سطر والے دن سے گنیں۔ وقت ختم ہونے سے پہلے دستخط شدہ تحریری اقرار سے نئی مدت شروع ہوتی ہے (دفعہ 18)۔"))
    if act == "COI" and s["no"] in ("14", "19", "20", "21", "21A", "22", "23", "24", "25", "32"):
        out.append(("This is a fundamental right. If a government body breaks it, you can go straight to the High Court (Article 226) or the Supreme Court (Article 32).", "यह मौलिक अधिकार है। सरकारी संस्था इसे तोड़े तो सीधे उच्च न्यायालय (अनुच्छेद 226) या सर्वोच्च न्यायालय (अनुच्छेद 32) जा सकते हैं।", "یہ بنیادی حق ہے۔ سرکاری ادارہ اسے توڑے تو سیدھے ہائی کورٹ (آرٹیکل 226) یا سپریم کورٹ (آرٹیکل 32) جا سکتے ہیں۔"))
    if not out:
        out.append(("A short rule. Read it together with the sections before and after it.", "छोटा नियम है। इसे पहले और बाद की धाराओं के साथ पढ़िए।", "چھوٹا اصول ہے۔ اسے پہلے اور بعد کی دفعات کے ساتھ پڑھیں۔"))
    return out
