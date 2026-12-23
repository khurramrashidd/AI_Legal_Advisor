"""Know-your-rights cards, emergency help, helplines, free-lawyer rules and court words."""

from __future__ import annotations

RIGHTS = {
    "arrest": ("lock", ("When police stop or arrest you", "पुलिस रोके या गिरफ़्तार करे", "پولیس روکے یا گرفتار کرے"), "arrest", [
        ("You must be told why, in writing and in a language you understand.", "कारण लिखित में और आपकी समझ की भाषा में बताना होगा।", "وجہ تحریری اور آپ کی سمجھ کی زبان میں بتانی ہو گی۔"),
        ("One person of your choice must be informed.", "आपकी पसंद के एक व्यक्ति को ख़बर देनी होगी।", "آپ کی پسند کے ایک شخص کو خبر دینی ہو گی۔"),
        ("You can meet a lawyer. If you cannot pay, it is free: 15100.", "आप वकील से मिल सकते हैं। पैसे न हों तो मुफ़्त: 15100।", "آپ وکیل سے مل سکتے ہیں۔ پیسے نہ ہوں تو مفت: 15100۔"),
        ("You must be before a Magistrate within 24 hours.", "24 घंटे में मजिस्ट्रेट के सामने पेश करना होगा।", "24 گھنٹے میں مجسٹریٹ کے سامنے پیش کرنا ہو گا۔"),
        ("Beating or torture is never legal. Tell the Magistrate and the doctor.", "मारपीट या यातना कभी क़ानूनी नहीं। मजिस्ट्रेट और डॉक्टर को बताइए।", "مارپیٹ یا اذیت کبھی قانونی نہیں۔ مجسٹریٹ اور ڈاکٹر کو بتائیں۔"),
        ("You need not sign a confession. A confession to the police is not proof in court.", "आपको क़बूलनामे पर हस्ताक्षर नहीं करने। पुलिस के सामने क़बूलनामा अदालत में सबूत नहीं।", "آپ کو اعترافِ جرم پر دستخط نہیں کرنے۔ پولیس کے سامنے اعتراف عدالت میں ثبوت نہیں۔")]),
    "women": ("women", ("Women", "महिलाएँ", "خواتین"), "dv", [
        ("Free lawyer for every woman, whatever her income: 15100.", "हर महिला को मुफ़्त वकील, आय कुछ भी हो: 15100।", "ہر عورت کو مفت وکیل، آمدنی کچھ بھی ہو: 15100۔"),
        ("Search or arrest of a woman is done by a woman officer, with respect for her dignity.", "महिला की तलाशी या गिरफ़्तारी महिला अधिकारी, गरिमा के साथ, करेगी।", "عورت کی تلاشی یا گرفتاری خاتون افسر، عزت کے ساتھ، کرے گی۔"),
        ("Police question a woman at her home, not at the police station, unless she agrees to go.", "पुलिस महिला से घर पर पूछताछ करे, थाने में नहीं, जब तक वह ख़ुद न जाना चाहे।", "پولیس عورت سے گھر پر پوچھ گچھ کرے، تھانے میں نہیں، جب تک وہ خود نہ جانا چاہے۔"),
        ("A Zero FIR can be filed at any police station.", "ज़ीरो FIR किसी भी थाने में हो सकती है।", "زیرو FIR کسی بھی تھانے میں ہو سکتی ہے۔"),
        ("Equal pay for the same work, and 26 weeks of paid maternity leave for the first two children where the law applies.", "समान काम का समान वेतन, और जहाँ क़ानून लागू है वहाँ पहले दो बच्चों पर 26 हफ़्ते की सवेतन मातृत्व छुट्टी।", "ایک جیسے کام کی برابر تنخواہ، اور جہاں قانون لاگو ہے وہاں پہلے دو بچوں پر 26 ہفتے کی بامعاوضہ زچگی چھٹی۔"),
        ("Hospitals must treat a survivor of sexual violence or acid attack free and at once.", "यौन हिंसा या तेज़ाब हमले की पीड़िता का इलाज अस्पताल को तुरंत और मुफ़्त करना होगा।", "جنسی تشدد یا تیزاب حملے کی متاثرہ کا علاج ہسپتال کو فوراً اور مفت کرنا ہو گا۔")]),
    "tenants": ("home", ("Tenants", "किरायेदार", "کرایہ دار"), "eviction", [
        ("Ask for a written agreement and a receipt for every payment.", "लिखित क़रार और हर भुगतान की रसीद माँगिए।", "تحریری معاہدہ اور ہر ادائیگی کی رسید مانگیں۔"),
        ("You can be removed only through notice and a legal order, not by force.", "आपको नोटिस और क़ानूनी आदेश से ही हटाया जा सकता है, ज़बरदस्ती नहीं।", "آپ کو نوٹس اور قانونی حکم سے ہی ہٹایا جا سکتا ہے، زبردستی نہیں۔"),
        ("Water and electricity may not be cut to force you out.", "निकालने के लिए पानी-बिजली नहीं काटी जा सकती।", "نکالنے کے لیے پانی بجلی نہیں کاٹی جا سکتی۔"),
        ("The landlord should not enter at any time without telling you.", "मकान मालिक बिना बताए कभी भी अंदर नहीं आ सकता।", "مالک مکان بغیر بتائے کبھی بھی اندر نہیں آ سکتا۔"),
        ("The deposit comes back when you leave, minus real dues.", "छोड़ने पर जमा राशि, असली बक़ाया काटकर, वापस मिलती है।", "چھوڑنے پر ڈپازٹ، اصلی بقایا کاٹ کر، واپس ملتا ہے۔")]),
    "workers": ("jobs", ("Workers", "कामगार", "مزدور"), "wages", [
        ("Every worker has a right to at least the minimum wage and to an appointment letter.", "हर कामगार को कम से कम न्यूनतम वेतन और नियुक्ति पत्र का हक़ है।", "ہر مزدور کو کم از کم مقررہ اجرت اور تقرری خط کا حق ہے۔"),
        ("Monthly wages by the 7th. All dues within two working days when the job ends.", "महीने का वेतन 7 तारीख़ तक। नौकरी ख़त्म होने पर सारा हिसाब दो कामकाजी दिन में।", "مہینے کی تنخواہ 7 تاریخ تک۔ نوکری ختم ہونے پر سارا حساب دو کاروباری دن میں۔"),
        ("Overtime is paid at twice the normal rate, and only with your consent.", "ओवरटाइम दोगुने दर पर, और सिर्फ़ आपकी सहमति से।", "اوور ٹائم دگنی شرح پر، اور صرف آپ کی رضامندی سے۔"),
        ("Fixed-term workers get gratuity after one year; permanent workers after five.", "निश्चित अवधि वाले कामगार को एक साल पर ग्रेच्युटी; स्थायी को पाँच साल पर।", "مقررہ مدت والے مزدور کو ایک سال پر گریجویٹی؛ مستقل کو پانچ سال پر۔"),
        ("Bonded labour and keeping your papers to stop you leaving are illegal.", "बंधुआ मज़दूरी और आपको रोकने के लिए काग़ज़ रख लेना ग़ैर-क़ानूनी है।", "بندھوا مزدوری اور آپ کو روکنے کے لیے کاغذ رکھ لینا غیر قانونی ہے۔")]),
    "consumers": ("box", ("Consumers", "उपभोक्ता", "صارفین"), "consumer", [
        ("You have a right to a bill, to true information and to safe goods.", "बिल, सही जानकारी और सुरक्षित सामान आपका हक़ है।", "بل، صحیح معلومات اور محفوظ سامان آپ کا حق ہے۔"),
        ("\"No refund, no exchange\" on a bill does not cover a faulty product.", "बिल पर \"वापसी नहीं\" लिखा होना ख़राब सामान पर लागू नहीं होता।", "بل پر \"واپسی نہیں\" لکھا ہونا خراب سامان پر لاگو نہیں ہوتا۔"),
        ("No one may charge more than the printed MRP.", "छपी MRP से ज़्यादा कोई नहीं ले सकता।", "چھپی MRP سے زیادہ کوئی نہیں لے سکتا۔"),
        ("A restaurant service charge is your choice. Say no if you wish.", "रेस्तराँ का सर्विस चार्ज आपकी मर्ज़ी है। न चाहें तो मना कीजिए।", "ریستوراں کا سروس چارج آپ کی مرضی ہے۔ نہ چاہیں تو منع کریں۔"),
        ("Free help on 1915. File yourself, without a lawyer, on e-jagriti.gov.in.", "1915 पर मुफ़्त मदद। बिना वकील e-jagriti.gov.in पर ख़ुद दायर कीजिए।", "1915 پر مفت مدد۔ بغیر وکیل e-jagriti.gov.in پر خود دائر کریں۔")]),
    "students": ("education", ("Students", "छात्र", "طلبہ"), "online_abuse", [
        ("Ragging is banned. Helpline 1800-180-5522, day and night, and antiragging.in.", "रैगिंग मना है। हेल्पलाइन 1800-180-5522, दिन-रात, और antiragging.in।", "ریگنگ منع ہے۔ ہیلپ لائن 1800-180-5522، دن رات، اور antiragging.in۔"),
        ("A college may not keep your original certificates to force you to stay or pay.", "कॉलेज आपको रोकने या पैसा वसूलने के लिए असली प्रमाण पत्र नहीं रख सकता।", "کالج آپ کو روکنے یا پیسہ وصولنے کے لیے اصل سرٹیفکیٹ نہیں رکھ سکتا۔"),
        ("You can see your checked answer sheet through RTI.", "RTI से अपनी जाँची हुई उत्तर पुस्तिका देख सकते हैं।", "RTI سے اپنی جانچی ہوئی جوابی کاپی دیکھ سکتے ہیں۔"),
        ("Fee refund after leaving follows the UGC refund rules for that year.", "छोड़ने पर फ़ीस वापसी उस साल के UGC नियमों से होती है।", "چھوڑنے پر فیس واپسی اس سال کے UGC اصولوں سے ہوتی ہے۔"),
        ("Children aged 6 to 14 have free schooling as a right. Child helpline: 1098.", "6 से 14 साल के बच्चों को मुफ़्त पढ़ाई का हक़ है। चाइल्ड हेल्पलाइन: 1098।", "6 سے 14 سال کے بچوں کو مفت پڑھائی کا حق ہے۔ چائلڈ ہیلپ لائن: 1098۔")]),
}

# key, icon, title, phone numbers, first hour, guide
EMERGENCY = [
    ("dv", "alert", ("Violence at home", "घर में हिंसा", "گھر میں تشدد"), ("112", "181"), [
        ("Get to a room with a way out, or to a neighbour. Call 112.", "ऐसे कमरे में जाइए जहाँ से निकल सकें, या पड़ोसी के यहाँ। 112 पर कॉल कीजिए।", "ایسے کمرے میں جائیں جہاں سے نکل سکیں، یا پڑوسی کے یہاں۔ 112 پر کال کریں۔"),
        ("Take your phone, ID, money, medicines and the children if it is safe.", "सुरक्षित हो तो फ़ोन, पहचान पत्र, पैसे, दवाएँ और बच्चों को साथ लीजिए।", "محفوظ ہو تو فون، شناختی کارڈ، پیسے، دوائیں اور بچوں کو ساتھ لیں۔"),
        ("See a doctor and ask for the medical paper.", "डॉक्टर को दिखाइए और मेडिकल काग़ज़ लीजिए।", "ڈاکٹر کو دکھائیں اور میڈیکل کاغذ لیں۔"),
        ("Call 181 for a One Stop Centre: shelter, counselling and legal help.", "वन स्टॉप सेंटर के लिए 181: आसरा, सलाह और क़ानूनी मदद।", "ون اسٹاپ سینٹر کے لیے 181: پناہ، مشورہ اور قانونی مدد۔")]),
    ("cyber", "laptop", ("Money going in a fraud", "ठगी में पैसा जा रहा है", "فراڈ میں پیسہ جا رہا ہے"), ("1930",), [
        ("Hang up. Police and courts never arrest or take money on a video call.", "फ़ोन काटिए। पुलिस और अदालत वीडियो कॉल पर न गिरफ़्तार करती हैं न पैसा लेती हैं।", "فون کاٹیں۔ پولیس اور عدالت ویڈیو کال پر نہ گرفتار کرتی ہیں نہ پیسہ لیتی ہیں۔"),
        ("Call 1930 now, then your bank to block the card, UPI and net banking.", "अभी 1930, फिर बैंक को कार्ड, UPI और नेट बैंकिंग बंद करने के लिए।", "ابھی 1930، پھر بینک کو کارڈ، UPI اور نیٹ بینکنگ بند کرنے کے لیے۔"),
        ("Turn on flight mode if you installed an app they sent. Change passwords from another device.", "उनका भेजा ऐप डाला हो तो फ़्लाइट मोड चालू कीजिए। दूसरे फ़ोन से पासवर्ड बदलिए।", "ان کا بھیجا ایپ ڈالا ہو تو فلائٹ موڈ چالو کریں۔ دوسرے فون سے پاس ورڈ بدلیں۔"),
        ("Do not delete chats. File on cybercrime.gov.in.", "चैट मत हटाइए। cybercrime.gov.in पर दर्ज कीजिए।", "چیٹ نہ ہٹائیں۔ cybercrime.gov.in پر درج کریں۔")]),
    ("arrest", "lock", ("Police are taking someone", "पुलिस किसी को ले जा रही है", "پولیس کسی کو لے جا رہی ہے"), ("15100", "112"), [
        ("Note the time, officers' names, vehicle and police station.", "समय, अफ़सरों के नाम, गाड़ी और थाना लिखिए।", "وقت، افسروں کے نام، گاڑی اور تھانہ لکھیں۔"),
        ("Ask for the reason in writing and the arrest memo.", "कारण लिखित में और गिरफ़्तारी मेमो माँगिए।", "وجہ تحریری اور گرفتاری میمو مانگیں۔"),
        ("Call a lawyer or 15100. Go to the police station with an ID and any medicines.", "वकील या 15100 को कॉल कीजिए। पहचान पत्र और दवाएँ लेकर थाने जाइए।", "وکیل یا 15100 کو کال کریں۔ شناختی کارڈ اور دوائیں لے کر تھانے جائیں۔"),
        ("Be at the Magistrate's court within 24 hours, with papers for bail.", "24 घंटे के अंदर ज़मानत के काग़ज़ लेकर मजिस्ट्रेट की अदालत पहुँचिए।", "24 گھنٹے کے اندر ضمانت کے کاغذ لے کر مجسٹریٹ کی عدالت پہنچیں۔")]),
    ("eviction", "home", ("Being thrown out of my home", "घर से निकाला जा रहा है", "گھر سے نکالا جا رہا ہے"), ("112", "15100"), [
        ("Do not fight. Call 112 if there is force.", "झगड़ा मत कीजिए। ज़बरदस्ती हो तो 112।", "جھگڑا نہ کریں۔ زبردستی ہو تو 112۔"),
        ("Ask to see a court order. Take a photo of it.", "अदालत का आदेश दिखाने को कहिए। उसकी फ़ोटो लीजिए।", "عدالت کا حکم دکھانے کو کہیں۔ اس کی تصویر لیں۔"),
        ("Film your things and the locks. Keep rent proof with you.", "सामान और तालों का वीडियो बनाइए। किराये का सबूत साथ रखिए।", "سامان اور تالوں کی ویڈیو بنائیں۔ کرائے کا ثبوت ساتھ رکھیں۔"),
        ("Call 15100 the same day and ask for a stay from the court.", "उसी दिन 15100 पर कॉल कीजिए और अदालत से रोक माँगिए।", "اسی دن 15100 پر کال کریں اور عدالت سے روک مانگیں۔")]),
]

HELPLINES = [("112", ("Police, fire, ambulance", "पुलिस, आग, एम्बुलेंस", "پولیس، آگ، ایمبولینس")), ("15100", ("Free lawyer (NALSA)", "मुफ़्त वकील (NALSA)", "مفت وکیل (NALSA)")), ("14454", ("Tele-Law advice", "टेली-लॉ सलाह", "ٹیلی لا مشورہ")),
             ("181", ("Women", "महिलाएँ", "خواتین")), ("1098", ("Children", "बच्चे", "بچے")), ("1930", ("Cyber fraud", "साइबर ठगी", "سائبر فراڈ")), ("1915", ("Consumers", "उपभोक्ता", "صارفین")), ("14567", ("Senior citizens", "बुज़ुर्ग", "بزرگ")), ("14416", ("Mental health (Tele-MANAS)", "मन की सेहत (टेली-मानस)", "ذہنی صحت (ٹیلی مانس)"))]

# Section 12, Legal Services Authorities Act: free whatever the income
AID_GROUPS = [("woman", ("Woman", "महिला", "عورت")), ("child", ("Under 18", "18 साल से कम", "18 سال سے کم")), ("scst", ("Scheduled Caste or Scheduled Tribe", "अनुसूचित जाति या जनजाति", "درج فہرست ذات یا قبیلہ")), ("disability", ("Person with a disability or mental illness", "विकलांग या मानसिक रोगी", "معذور یا ذہنی مریض")),
              ("custody", ("In custody or jail", "हिरासत या जेल में", "حراست یا جیل میں")), ("worker", ("Industrial worker", "औद्योगिक कामगार", "صنعتی مزدور")), ("traffick", ("Victim of trafficking or forced labour", "मानव तस्करी या जबरन मज़दूरी का शिकार", "انسانی اسمگلنگ یا جبری مزدوری کا شکار")), ("disaster", ("Victim of a disaster, riot or caste violence", "आपदा, दंगे या जातीय हिंसा का शिकार", "آفت، فساد یا ذات پر مبنی تشدد کا شکار"))]
# Yearly income ceilings published by NALSA; States revise them, so the page always says to confirm on 15100.
AID_INCOME = {"Andhra Pradesh": 300000, "Arunachal Pradesh": 100000, "Assam": 300000, "Bihar": 150000, "Chhattisgarh": 150000, "Goa": 300000, "Gujarat": 100000, "Haryana": 300000, "Himachal Pradesh": 300000, "Jammu and Kashmir": 300000, "Jharkhand": 300000, "Karnataka": 300000, "Kerala": 300000, "Madhya Pradesh": 200000,
              "Maharashtra": 300000, "Manipur": 300000, "Meghalaya": 300000, "Mizoram": 25000, "Nagaland": 100000, "Odisha": 300000, "Punjab": 300000, "Rajasthan": 300000, "Sikkim": 300000, "Tamil Nadu": 300000, "Telangana": 300000, "Tripura": 150000, "Uttar Pradesh": 300000, "Uttarakhand": 300000, "West Bengal": 100000,
              "Andaman and Nicobar Islands": 300000, "Chandigarh": 300000, "Dadra and Nagar Haveli": 15000, "Daman and Diu": 100000, "Delhi": 300000, "Ladakh": 100000, "Puducherry": 100000}
AID_CARRY = [("Identity and address proof", "पहचान और पता प्रमाण", "شناختی اور پتے کا ثبوت"), ("Papers about the case: notice, FIR, agreement", "मामले के काग़ज़: नोटिस, FIR, क़रार", "معاملے کے کاغذ: نوٹس، FIR، معاہدہ"), ("Income certificate or affidavit, only if you qualify by income", "आय प्रमाण पत्र या हलफ़नामा, सिर्फ़ आय के आधार पर हो तो", "آمدنی سرٹیفکیٹ یا حلف نامہ، صرف آمدنی کی بنیاد پر ہو تو"), ("A short note of dates: what happened and when", "तारीख़ों की छोटी सूची: क्या, कब हुआ", "تاریخوں کی مختصر فہرست: کیا، کب ہوا")]

# word, (English, Hindi, Urdu meaning)
WORDS = [
    ("FIR", ("First Information Report: the police record that starts a criminal case.", "प्रथम सूचना रिपोर्ट: पुलिस का वह दस्तावेज़ जिससे आपराधिक मामला शुरू होता है।", "پہلی اطلاعی رپورٹ: پولیس کا وہ دستاویز جس سے فوجداری معاملہ شروع ہوتا ہے۔")),
    ("Zero FIR", ("An FIR taken by any police station and then sent to the right one.", "किसी भी थाने में लिखी FIR, जो बाद में सही थाने भेजी जाती है।", "کسی بھی تھانے میں لکھی FIR، جو بعد میں صحیح تھانے بھیجی جاتی ہے۔")),
    ("Cognizable offence", ("A serious offence where police can arrest and investigate without a court order.", "गंभीर अपराध जिसमें पुलिस अदालत के आदेश के बिना गिरफ़्तारी और जाँच कर सकती है।", "سنگین جرم جس میں پولیس عدالت کے حکم کے بغیر گرفتاری اور تفتیش کر سکتی ہے۔")),
    ("Bail", ("Release from custody on a promise to come to court.", "अदालत आने के वादे पर हिरासत से छूटना।", "عدالت آنے کے وعدے پر حراست سے رہائی۔")),
    ("Anticipatory bail", ("Bail asked for before arrest.", "गिरफ़्तारी से पहले माँगी ज़मानत।", "گرفتاری سے پہلے مانگی ضمانت۔")),
    ("Surety", ("A person who promises the court that you will appear, and pays if you do not.", "वह व्यक्ति जो आपके हाज़िर होने की ज़िम्मेदारी लेता है और न आने पर पैसा देता है।", "وہ شخص جو آپ کے حاضر ہونے کی ذمہ داری لیتا ہے اور نہ آنے پر پیسہ دیتا ہے۔")),
    ("Remand", ("A Magistrate's order to keep a person in police or jail custody for some days.", "मजिस्ट्रेट का आदेश कि व्यक्ति कुछ दिन पुलिस या जेल हिरासत में रहे।", "مجسٹریٹ کا حکم کہ شخص کچھ دن پولیس یا جیل حراست میں رہے۔")),
    ("Charge sheet", ("The final police report to the court naming the accused and the proof.", "अदालत को पुलिस की अंतिम रिपोर्ट, जिसमें आरोपी और सबूत होते हैं।", "عدالت کو پولیس کی آخری رپورٹ، جس میں ملزم اور ثبوت ہوتے ہیں۔")),
    ("Summons", ("A court paper telling you to come or to bring documents.", "अदालत का काग़ज़ जो आने या दस्तावेज़ लाने को कहता है।", "عدالت کا کاغذ جو آنے یا دستاویز لانے کو کہتا ہے۔")),
    ("Warrant", ("A court order to arrest or search.", "गिरफ़्तारी या तलाशी का अदालती आदेश।", "گرفتاری یا تلاشی کا عدالتی حکم۔")),
    ("Affidavit", ("A written statement you swear is true. A false one is a crime.", "लिखित बयान जिसे आप शपथ से सच बताते हैं। झूठा देना अपराध है।", "تحریری بیان جسے آپ قسم سے سچ بتاتے ہیں۔ جھوٹا دینا جرم ہے۔")),
    ("Vakalatnama", ("The paper that gives a lawyer power to act for you. Read it before signing.", "वह काग़ज़ जो वकील को आपकी ओर से काम करने का अधिकार देता है। पढ़कर हस्ताक्षर कीजिए।", "وہ کاغذ جو وکیل کو آپ کی طرف سے کام کرنے کا اختیار دیتا ہے۔ پڑھ کر دستخط کریں۔")),
    ("Plaintiff", ("The person who files a civil case.", "दीवानी मुक़दमा दायर करने वाला।", "دیوانی مقدمہ دائر کرنے والا۔")),
    ("Defendant", ("The person a civil case is filed against.", "जिसके ख़िलाफ़ दीवानी मुक़दमा है।", "جس کے خلاف دیوانی مقدمہ ہے۔")),
    ("Petitioner", ("The person who files a petition.", "याचिका दायर करने वाला।", "عرضی دائر کرنے والا۔")),
    ("Respondent", ("The person who answers a petition or appeal.", "याचिका या अपील का जवाब देने वाला।", "عرضی یا اپیل کا جواب دینے والا۔")),
    ("Stay order", ("A court order to stop something for now.", "किसी काम को फ़िलहाल रोकने का अदालती आदेश।", "کسی کام کو فی الحال روکنے کا عدالتی حکم۔")),
    ("Injunction", ("A court order to do or not do a certain thing.", "कोई काम करने या न करने का अदालती आदेश।", "کوئی کام کرنے یا نہ کرنے کا عدالتی حکم۔")),
    ("Decree", ("The final decision in a civil case.", "दीवानी मामले का अंतिम फ़ैसला।", "دیوانی معاملے کا آخری فیصلہ۔")),
    ("Ex parte", ("Decided when one side did not come.", "एक पक्ष के न आने पर दिया गया फ़ैसला।", "ایک فریق کے نہ آنے پر دیا گیا فیصلہ۔")),
    ("Adjournment", ("Moving the hearing to another date.", "सुनवाई दूसरी तारीख़ पर टालना।", "سماعت دوسری تاریخ پر ٹالنا۔")),
    ("Cause list", ("The day's list of cases in a court.", "अदालत के दिन के मामलों की सूची।", "عدالت کے دن کے معاملوں کی فہرست۔")),
    ("CNR number", ("A 16-character number for your case on eCourts. Keep it safe.", "eCourts पर आपके मामले का 16 अक्षर का नंबर। सँभालकर रखिए।", "eCourts پر آپ کے معاملے کا 16 حرف کا نمبر۔ سنبھال کر رکھیں۔")),
    ("Limitation", ("The time within which you must go to court.", "वह समय जिसके अंदर अदालत जाना होता है।", "وہ وقت جس کے اندر عدالت جانا ہوتا ہے۔")),
    ("Condonation of delay", ("Asking the court to accept a late filing for a good reason.", "ठीक कारण बताकर देर से दायर करने की माफ़ी माँगना।", "ٹھیک وجہ بتا کر دیر سے دائر کرنے کی معافی مانگنا۔")),
    ("Jurisdiction", ("Which court has the power to hear a matter.", "किस अदालत को मामला सुनने का अधिकार है।", "کس عدالت کو معاملہ سننے کا اختیار ہے۔")),
    ("Appeal", ("Asking a higher court to change a decision.", "ऊपरी अदालत से फ़ैसला बदलने की माँग।", "اوپری عدالت سے فیصلہ بدلنے کی مانگ۔")),
    ("Revision", ("A higher court checks whether a lower court acted within the law.", "ऊपरी अदालत देखती है कि निचली अदालत ने क़ानून के अंदर काम किया या नहीं।", "اوپری عدالت دیکھتی ہے کہ نچلی عدالت نے قانون کے اندر کام کیا یا نہیں۔")),
    ("Writ petition", ("A request to a High Court or the Supreme Court when a government body breaks your rights.", "सरकारी संस्था आपके अधिकार तोड़े तो उच्च या सर्वोच्च न्यायालय में याचिका।", "سرکاری ادارہ آپ کے حقوق توڑے تو ہائی کورٹ یا سپریم کورٹ میں عرضی۔")),
    ("PIL", ("Public Interest Litigation: a case for the public, not for private gain.", "जनहित याचिका: जनता के लिए मामला, निजी फ़ायदे के लिए नहीं।", "مفادِ عامہ کی عرضی: عوام کے لیے معاملہ، ذاتی فائدے کے لیے نہیں۔")),
    ("Quash", ("To cancel, for example an FIR.", "रद्द करना, जैसे FIR।", "رد کرنا، جیسے FIR۔")),
    ("Acquittal", ("Found not guilty.", "दोषी न पाया जाना, बरी होना।", "بے قصور قرار پانا، بری ہونا۔")),
    ("Conviction", ("Found guilty.", "दोषी ठहराया जाना।", "مجرم قرار پانا۔")),
    ("Compoundable offence", ("An offence the two sides may settle.", "अपराध जिसमें दोनों पक्ष समझौता कर सकते हैं।", "جرم جس میں دونوں فریق سمجھوتہ کر سکتے ہیں۔")),
    ("Lok Adalat", ("A settlement court. No fee, and its award is final.", "समझौते की अदालत। फ़ीस नहीं, और फ़ैसला अंतिम होता है।", "سمجھوتے کی عدالت۔ فیس نہیں، اور فیصلہ آخری ہوتا ہے۔")),
    ("Mediation", ("A neutral person helps both sides agree. Nobody is forced.", "एक निष्पक्ष व्यक्ति सहमति में मदद करता है। कोई मजबूरी नहीं।", "ایک غیر جانبدار شخص اتفاق میں مدد کرتا ہے۔ کوئی مجبوری نہیں۔")),
    ("Arbitration", ("A private judge chosen by contract decides the dispute.", "क़रार से चुना निजी निर्णायक विवाद का फ़ैसला करता है।", "معاہدے سے چنا نجی ثالث تنازع کا فیصلہ کرتا ہے۔")),
    ("Legal notice", ("A formal letter before a case, saying what you want and by when.", "मुक़दमे से पहले की औपचारिक चिट्ठी, जिसमें आपकी माँग और समय होता है।", "مقدمے سے پہلے کی رسمی چٹھی، جس میں آپ کی مانگ اور وقت ہوتا ہے۔")),
    ("Power of attorney", ("A paper that lets someone act for you in set matters.", "वह काग़ज़ जिससे कोई तय कामों में आपकी जगह काम कर सकता है।", "وہ کاغذ جس سے کوئی مقررہ کاموں میں آپ کی جگہ کام کر سکتا ہے۔")),
    ("Stamp duty", ("A State tax on legal papers such as agreements.", "क़रार जैसे क़ानूनी काग़ज़ों पर राज्य का कर।", "معاہدے جیسے قانونی کاغذوں پر ریاست کا ٹیکس۔")),
    ("Notary", ("A person allowed by law to certify signatures and copies.", "हस्ताक्षर और प्रतियाँ प्रमाणित करने का अधिकार रखने वाला।", "دستخط اور نقلیں تصدیق کرنے کا اختیار رکھنے والا۔")),
    ("Burden of proof", ("Who has to prove a fact.", "कौन-सी बात किसे साबित करनी है।", "کون سی بات کسے ثابت کرنی ہے۔")),
    ("Cross-examination", ("Questions the other side asks a witness.", "दूसरे पक्ष का गवाह से सवाल पूछना, जिरह।", "دوسرے فریق کا گواہ سے سوال پوچھنا، جرح۔")),
    ("Caveat", ("A request to be heard before any order is given in a case you expect.", "अनुरोध कि आपके ख़िलाफ़ कोई आदेश देने से पहले आपको सुना जाए।", "درخواست کہ آپ کے خلاف کوئی حکم دینے سے پہلے آپ کو سنا جائے۔")),
    ("Maintenance", ("Monthly money for a wife, child or parent who cannot support themselves.", "अपना गुज़ारा न कर सकने वाली पत्नी, बच्चे या माता-पिता के लिए मासिक रक़म।", "اپنا گزارا نہ کر سکنے والی بیوی، بچے یا والدین کے لیے ماہانہ رقم۔")),
    ("Probate", ("Court approval that a will is genuine.", "वसीयत असली होने की अदालती मंज़ूरी।", "وصیت اصلی ہونے کی عدالتی منظوری۔")),
]
