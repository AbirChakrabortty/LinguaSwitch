"""Author-defined parallel patterns. No external tokenizer or translation service."""

import re, json, random
from pathlib import Path

from tokenizer import LANG, source


def table(s):
    rows = [line.split("|") for line in s.strip().splitlines()]
    assert all(len(r) == len(LANG) for r in rows)
    return rows


# Columns follow LANG. In each language, X is a noun with its article where needed.
events = table("""
the meeting|बैठक|মিটিং
the exam|परीक्षा|পরীক্ষা
the class|कक्षा|ক্লাস
the interview|साक्षात्कार|ইন্টারভিউ
the presentation|प्रस्तुति|উপস্থাপনা
the call|कॉल|কল
the workshop|कार्यशाला|কর্মশালা
the appointment|मुलाकात|অ্যাপয়েন্টমেন্ট
the lecture|व्याख्यान|লেকচার
the match|मैच|ম্যাচ
""")
objects = table("""
the report|रिपोर्ट|রিপোর্ট
the file|फ़ाइल|ফাইল
the message|संदेश|বার্তা
the homework|गृहकार्य|বাড়ির কাজ
the email|ईमेल|ইমেল
the book|किताब|বই
the assignment|असाइनमेंट|অ্যাসাইনমেন্ট
the document|दस्तावेज़|নথি
the link|लिंक|লিঙ্ক
the project|परियोजना|প্রকল্প
the photo|तस्वीर|ছবি
the address|पता|ঠিকানা
""")
dates = table("""
today|आज|আজ
tomorrow|कल|আগামীকাল
yesterday|कल|গতকাল
this evening|आज शाम|আজ সন্ধ্যায়
tomorrow morning|कल सुबह|আগামীকাল সকালে
next week|अगले सप्ताह|আগামী সপ্তাহে
last week|पिछले सप्ताह|গত সপ্তাহে
""")
# Input variations and parallel references. X = object/event, D = date, T = clock time.
patterns = []


def add(kind, forms, refs):
    languages = refs.split("|")
    assert len(languages) == len(LANG)
    patterns.append((kind, forms.split("|"), languages))


add(
    "e",
    "D mera X ache|D mera X hai|D meri X hai|meri X D hai|D amar X ache|amar D X ache|amar X D ache|D I have a X|I have a X D|D i have an X",
    "I have X D|D मेरी X है|D আমার X আছে",
)
add(
    "e",
    "D X hai|D X hogi|D X hoga|X D hai|X is D|D X ache|D X hobe|X D hobe|X will be D",
    "X is D|X D है|D X আছে",
)
add(
    "c",
    "D X cancel hoyechilo|D X cancel ho gayi thi|X D cancel hua|D X cancel ho gaya|D X cancel ho gayi|X was cancelled D|D X cancel hoyeche|D X cancel hoye geche|X was canceled D",
    "X was cancelled D|D X रद्द हो गई थी|D X বাতিল হয়েছে",
)
add(
    "e",
    "D X nahi hai|D no X|X D nahi hogi|D X nei|D X hobe na|there is no X D|no X D",
    "There is no X D|D X नहीं है|D X নেই",
)
add(
    "e",
    "D I have a X at T|D I have an X at T|I have a X D at T|D meri X T baje hai|D amar X T tay|D X at T|D X T baje hai",
    "I have X D at T|D मेरी X T बजे है|D আমার X T টায়",
)
add(
    "q",
    "X kab hai|when is the X|X kokhon|X kobe|X kab hogi",
    "When is X ?|X कब है ?|X কখন ?",
)
for suffix in ["", " D"]:
    tail = "D " if suffix else ""
    add(
        "o" + suffix,
        "|".join(
            [
                tail + x
                for x in [
                    "please send the X",
                    "please send X",
                    "please X bhejo",
                    "X bhej do",
                    "X pathao",
                    "please X pathao",
                    "X भेजो",
                    "कृपया X भेजें",
                ]
            ]
            + [
                x + suffix
                for x in [
                    "please send the X",
                    "please send X",
                    "send the X",
                    "please send me the X",
                ]
            ]
        ),
        f"Please send X{suffix}|कृपया {tail}X भेजें|দয়া করে {tail}X পাঠান",
    )
    add(
        "o" + suffix,
        "|".join(
            [
                tail + x
                for x in [
                    "please check the X",
                    "please check X",
                    "X check karo",
                    "please X check koro",
                ]
            ]
            + ["check the X" + suffix, "please check the X" + suffix]
        ),
        f"Please check X{suffix}|कृपया {tail}X जाँचें|দয়া করে {tail}X পরীক্ষা করুন",
    )
    add(
        "o" + suffix,
        "|".join(
            [
                tail + x
                for x in [
                    "mujhe X chahiye",
                    "amar X dorkar",
                    "I need the X",
                ]
            ]
            + ["I need the X" + suffix]
        ),
        f"I need X{suffix}|मुझे {tail}X चाहिए|আমার {tail}X দরকার",
    )
    add(
        "o" + suffix,
        "|".join(
            [tail + x for x in ["please bring the X", "X le aao", "X niye eso"]]
            + ["please bring the X" + suffix]
        ),
        f"Please bring X{suffix}|कृपया {tail}X लाएँ|দয়া করে {tail}X আনুন",
    )
fixed = table("""
Hello|नमस्ते|নমস্কার
How are you ?|आप कैसे हैं ?|তুমি কেমন আছো ?
I am fine|मैं ठीक हूँ|আমি ভালো আছি
Thank you|धन्यवाद|ধন্যবাদ
Thank you for your help|आपकी मदद के लिए धन्यवाद|আপনার সাহায্যের জন্য ধন্যবাদ
I need help|मुझे मदद चाहिए|আমার সাহায্য দরকার
Please call me|मुझे कॉल करें|আমাকে ফোন করুন
See you tomorrow|कल मिलते हैं|আগামীকাল দেখা হবে
Good morning|सुप्रभात|সুপ্রভাত
Good night|शुभ रात्रि|শুভ রাত্রি
Where are you ?|तुम कहाँ हो ?|তুমি কোথায় ?
What is your name ?|आपका नाम क्या है ?|তোমার নাম কী ?
I am going home|मैं घर जा रहा हूँ|আমি বাড়ি যাচ্ছি
I am at home|मैं घर पर हूँ|আমি বাড়িতে আছি
I am busy|मैं व्यस्त हूँ|আমি ব্যস্ত
I need water|मुझे पानी चाहिए|আমার জল দরকার
""")
aliases = [
    "hi|hey|namaste",
    "kaise ho|aap kaise hain|tum kaise ho|tumi kemon acho|how are you today",
    "main theek hoon|mai thik hu|ami bhalo achi",
    "thanks|shukriya|dhanyavad",
    "thanks for your help",
    "mujhe help chahiye|amar help dorkar|mujhe madad chahiye",
    "mujhe call karo|please mujhe call karo|call me",
    "kal milte hain|see you kal",
    "good morning",
    "good night",
    "tum kahan ho|tum kaha ho|tumi kothay",
    "aapka naam kya hai|tumhara naam kya hai",
    "main ghar ja raha hoon|mai ghar ja raha hu|ami bari jacchi|main home ja raha hu",
    "main ghar par hoon|mai ghar pe hu",
    "main busy hoon|mai busy hu|ami busy",
    "mujhe pani chahiye|mujhe paani chahiye",
]


fixed += table("""
Please help me|कृपया मेरी मदद करें|দয়া করে আমাকে সাহায্য করুন
Brother, please help me|भाई, कृपया मेरी मदद करें|ভাই, দয়া করে আমাকে সাহায্য করো
I am really confused|मैं सच में उलझन में हूँ|আমি সত্যিই বিভ্রান্ত
I am actually confused|दरअसल मैं उलझन में हूँ|আসলে আমি বিভ্রান্ত
I am tired|मैं थक गया हूँ|আমি ক্লান্ত
I am hungry|मुझे भूख लगी है|আমার খিদে পেয়েছে
I am sorry|मुझे माफ़ करें|আমি দুঃখিত
I love you|मैं तुमसे प्यार करता हूँ|আমি তোমাকে ভালোবাসি
What are you doing ?|तुम क्या कर रहे हो ?|তুমি কী করছো ?
I don't understand|मुझे समझ नहीं आया|আমি বুঝতে পারছি না
Please call me later|मुझे बाद में कॉल करें|আমাকে পরে ফোন করুন
I am on my way|मैं रास्ते में हूँ|আমি পথে আছি
Are you free now ?|क्या तुम अभी खाली हो ?|তুমি কি এখন ফ্রি ?
I am fine, thank you|मैं ठीक हूँ, धन्यवाद|আমি ভালো আছি, ধন্যবাদ
See you later|फिर मिलते हैं|পরে দেখা হবে
I am learning English|मैं अंग्रेज़ी सीख रहा हूँ|আমি ইংরেজি শিখছি
""")
aliases += [
    "please amake help koro|please help koro|please meri madad karo|amake help koro|please mujhe help karo|please help me",
    "bhai please amake help koro|bhai please help me|bhai meri help karo|bhai please help koro",
    "ami khub confused|main bahut confused hoon|ami really confused",
    "ami actually confused achi|ami actually confused|main actually confused hoon",
    "ami tired|ami tired achi|main tired hoon|ami klanto",
    "amar khide peyechhe|ami hungry|mujhe bhook lagi hai",
    "sorry|ami sorry|main sorry hoon",
    "ami tomake bhalobashi|ami tomake valobashi|main tumse pyar karta hoon",
    "tumi ki korcho|ki korcho|tum kya kar rahe ho|kya kar rahe ho",
    "ami bujhte parchi na|mujhe samajh nahi aaya|i do not understand",
    "amake pore call koro|mujhe baad mein call karo|call me later",
    "ami rastay achi|main raste mein hoon|i am on the way",
    "tumi ki ekhon free|tum abhi free ho|are you free abhi",
    "ami bhalo achi thanks|main theek hoon thanks",
    "pore dekha hobe|phir milte hain",
    "ami english shikhchi|main english seekh raha hoon",
]
add(
    "o",
    "tumi ki X complete korecho|X complete korecho|tumne X complete kiya|kya tumne X complete kiya|have you finished the X|did you complete the X|tumi ki X shesh korecho",
    "Have you finished X ?|क्या तुमने X पूरा कर लिया है ?|তুমি কি X শেষ করেছো ?",
)


def prepare():
    rows = {}

    def put(s, ref):
        key = source(s)
        if key and key not in rows:
            rows[key] = ref

    for line, extra in zip(fixed, aliases):
        for s in line + extra.split("|"):
            put(s, line)
    from informal import examples

    for phrase, targets in examples():
        put(phrase, targets)
    anchor = len(rows)
    for place, hi, bn in table("""
office|दफ़्तर|অফিস
school|स्कूल|স্কুল
college|कॉलेज|কলেজ
market|बाज़ार|বাজার
hospital|अस्पताल|হাসপাতাল
library|पुस्तकालय|লাইব্রেরি
university|विश्वविद्यालय|বিশ্ববিদ্যালয়
bank|बैंक|ব্যাংক
park|पार्क|পার্ক
"""):
        dest = place if place in ("school", "college", "university") else "the " + place
        for di in [0, 1, 3, 4, 5]:
            en_d, hi_d, bn_d = dates[di]
            for negative in [True, False]:
                targets = [
                    f"I will {'not ' if negative else ''}go to {dest} {en_d}",
                    f"मैं {hi_d} {hi} {'नहीं ' if negative else ''}जाऊँगा",
                    f"আমি {bn_d} {bn} যাব{' না' if negative else ''}",
                ]
                for day in {en_d: 0, hi_d: 0, bn_d: 0}:
                    for term in (place, bn, hi):
                        for form in [
                            f"ami {day} {term} jabo",
                            f"{day} ami {term} jabo",
                            f"{day} {term} jabo",
                        ]:
                            put(form + (" na" if negative else ""), targets)
                        put(
                            f"main {day} {term} {'nahi ' if negative else ''}jaunga",
                            targets,
                        )
                    put(
                        f"i will {'not ' if negative else ''}go to {dest} {day}",
                        targets,
                    )
                    if negative:
                        put(f"i won’t go to {dest} {day}", targets)
                for form in targets:
                    put(form, targets)
    for kind, forms, refs in patterns:
        for obj in objects if kind.startswith("o") else events:
            ds = (
                [0, 2, 6] if kind == "c" else [0, 1, 3, 4, 5] if "D" in refs[0] else [0]
            )
            for di in ds:
                d = dates[di]
                targets = []
                for i, ref in enumerate(refs):
                    noun = obj[i]
                    if i == 0 and "have X" in ref:
                        noun = ("an " if noun[4] in "aeiou" else "a ") + noun[4:]
                    if i == 0 and "no X" in ref:
                        noun = noun[4:]
                    if (
                        i == 1
                        and "मेरी X" in ref
                        and obj[0]
                        in ("the match", "the interview", "the lecture", "the call")
                    ):
                        ref = ref.replace("मेरी X", "मेरा X")
                    if (
                        i == 1
                        and "रद्द" in ref
                        and obj[0] in ["the match", "the interview", "the lecture"]
                    ):
                        ref = ref.replace("गई थी", "गया था")
                    targets.append(
                        re.sub(
                            r"\b[DXT]\b",
                            lambda m: {"D": d[i], "X": noun, "T": "<time>"}[m[0]],
                            ref,
                        )
                    )
                for form in forms:
                    # Keep the mixed English noun, vary the spelling and script of the date.
                    for day in dict.fromkeys(
                        [
                            d[0],
                            d[1],
                            d[2],
                        ]
                    ):
                        put(
                            form.replace("X", obj[0][4:])
                            .replace("D", day)
                            .replace("T", "<time>"),
                            targets,
                        )
                    if random.random() < 0.32:
                        put(
                            form.replace("X", obj[1])
                            .replace("D", d[1])
                            .replace("T", "<time>"),
                            targets,
                        )
                    if random.random() < 0.32:
                        put(
                            form.replace("X", obj[2])
                            .replace("D", d[2])
                            .replace("T", "<time>"),
                            targets,
                        )
    # Each source is assigned a selection of target languages. All variants of a
    # validation source stay out of training. Fixed greetings are training anchors.
    pairs = list(rows.items())

    anchors = pairs[:anchor]
    rest = pairs[anchor:]
    random.shuffle(rest)
    valid = rest[:300]
    training = rest[300:]
    vocab = (
        ["<pad>", "<s>", "</s>", "<unk>"]
        + ["@" + l for l in LANG]
        + sorted(
            set(w for s, ys in anchors + training for t in [s, *ys] for w in t.split())
        )
    )
    index = {w: i for i, w in enumerate(vocab)}

    def encode(entries):
        for s, ys in entries:
            langs = range(len(LANG))
            for i in langs:
                yield (
                    [index["@" + LANG[i]]] + [index.get(w, 3) for w in s.split()] + [2],
                    [1] + [index.get(w, 3) for w in ys[i].split()] + [2],
                )

    # A domain check, not a translation lookup. No validation text is used.
    edges = set()
    for sentence, _ in anchors + training:
        ws = ["<s>"] + sentence.split() + ["</s>"]
        edges.update(zip(ws, ws[1:]))
    isolated = {}
    for line in events + objects + dates:
        for term in line:
            isolated.setdefault(source(term), line)
        isolated[source(line[0].removeprefix("the "))] = line
    # Both words can mean yesterday or tomorrow. Avoid inventing a tense.
    isolated.pop("kal", None)
    Path("weights/domain.json").write_text(
        json.dumps({"edges": sorted(edges), "terms": isolated}, ensure_ascii=False)
    )
    encoded = list(encode(anchors)) * 6 + list(encode(training))
    Path("weights/vocab.json").write_text(json.dumps(vocab, ensure_ascii=False))
    Path("weights/validation.json").write_text(json.dumps(valid, ensure_ascii=False))
    return encoded, list(encode(valid)), [len(vocab), len(vocab), 64, 2]
