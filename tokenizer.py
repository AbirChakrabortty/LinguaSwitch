"""Word tokenizer for the multilingual conversation network."""

import re, unicodedata

LANG = ["English", "Hindi", "Bengali"]


def clean(s):
    return " ".join(
        re.sub(
            r'[.,!?।¿:;“”"]',
            " ",
            unicodedata.normalize("NFC", s).lower().replace("'", "’"),
        ).split()
    )


translit = {
    "aache": "ache",
    "aajke": "aaj",
    "achhe": "ache",
    "achhi": "achi",
    "aj": "aaj",
    "ajk": "aaj",
    "ajke": "aaj",
    "ase": "ache",
    "canceled": "cancelled",
    "gai": "gayi",
    "h": "hai",
    "hu": "hoon",
    "jbo": "jabo",
    "kalke": "kal",
    "korechho": "korecho",
    "nahin": "nahi",
    "nhi": "nahi",
    "pls": "please",
    "plz": "please",
    "thik": "theek",
    "valo": "bhalo",
    "अच्छा": "accha",
    "अच्छी": "acchi",
    "अभी": "abhi",
    "आज": "aaj",
    "ऑफिस": "office",
    "कब": "kab",
    "कर": "kar",
    "करना": "karna",
    "करें": "karo",
    "करो": "karo",
    "कल": "kal",
    "कहाँ": "kahan",
    "कृपया": "please",
    "क्या": "kya",
    "गई": "gayi",
    "गया": "gaya",
    "चाहिए": "chahiye",
    "जाऊँगा": "jaunga",
    "जाऊंगा": "jaunga",
    "ठीक": "theek",
    "तुम": "tum",
    "था": "tha",
    "थी": "thi",
    "दो": "do",
    "नही": "nahi",
    "नहीं": "nahi",
    "बजे": "baje",
    "भाई": "bhai",
    "भेज": "bhej",
    "भेजें": "bhejo",
    "भेजो": "bhejo",
    "मदद": "madad",
    "मीटिंग": "meeting",
    "मुझे": "mujhe",
    "मेरा": "mera",
    "मेरी": "meri",
    "मैं": "main",
    "शाम": "shaam",
    "सुबह": "subah",
    "हुआ": "hua",
    "हूँ": "hoon",
    "हूं": "hoon",
    "है": "hai",
    "हैं": "hain",
    "हो": "ho",
    "होगी": "hogi",
    "অফিস": "office",
    "আগামিকাল": "tomorrow",
    "আগামীকাল": "tomorrow",
    "আছ": "acho",
    "আছি": "achi",
    "আছে": "ache",
    "আছো": "acho",
    "আজ": "aaj",
    "আজকে": "aaj",
    "আমাকে": "amake",
    "আমার": "amar",
    "আমি": "ami",
    "কখন": "kokhon",
    "কবে": "kobe",
    "করেছ": "korecho",
    "করেছো": "korecho",
    "করো": "koro",
    "কাল": "kal",
    "কালকে": "kal",
    "কি": "ki",
    "কী": "ki",
    "কেমন": "kemon",
    "ক্লাস": "class",
    "গতকাল": "yesterday",
    "তুমি": "tumi",
    "দরকার": "dorkar",
    "না": "na",
    "নেই": "nei",
    "পাঠাও": "pathao",
    "প্লিজ": "please",
    "ভাই": "bhai",
    "ভালো": "bhalo",
    "মিটিং": "meeting",
    "যাব": "jabo",
    "যাবো": "jabo",
    "হবে": "hobe",
}


translit.update(
    {
        "তুই": "tui",
        "ওকে": "oke",
        "তাকে": "take",
        "আমাদের": "amader",
        "ওদের": "oder",
        "এটা": "eta",
        "চিনবি": "chinbi",
        "চিনবে": "chinbe",
        "চিনবী": "chinbi",
        "চিনবা": "chinbe",
        "বুঝবি": "bujhbi",
        "বুঝবে": "bujhbe",
        "দেখবি": "dekhbi",
        "দেখবে": "dekhbe",
        "আসবি": "ashbi",
        "আসবে": "ashbe",
        "যাবি": "jabi",
        "যাবে": "jabe",
        "tuii": "tui",
        "chhinbi": "chinbi",
        "chinby": "chinbi",
        "chinba": "chinbe",
        "cinbi": "chinbi",
        "cinbe": "chinbe",
        "chinbii": "chinbi",
        "bujbi": "bujhbi",
        "bujbe": "bujhbe",
        "asbi": "ashbi",
        "asbe": "ashbe",
        "amk": "amake",
        "amke": "amake",
    }
)


def source(s):
    words = [translit.get(w, w) for w in clean(s).split()]
    # "Nah" can stand alone in English. Interpret it as negation only after
    # a Bengali verb. Preserve cues for questions even when ki is omitted.
    if words:
        verb = r"(chinb[ie]|bujhb[ie]|dekhb[ie]|ashb[ie]|jab[ie]|jabo|hobe)"
        if words[-1].endswith("না") and re.fullmatch(
            verb, translit.get(words[-1][:-2], "")
        ):
            words[-1:] = [translit[words[-1][:-2]], "na"]
        joined = re.fullmatch(verb + r"(?:na+h*|না)", words[-1])
        if joined:
            words[-1:] = [joined[1], "na"]
        if (
            len(words) >= 2
            and re.fullmatch(verb, words[-2])
            and re.fullmatch(r"na+h*", words[-1])
        ):
            words[-1] = "na"
        if (
            words[0] in {"tui", "tumi"}
            and len(words) >= 2
            and words[1] != "ki"
            and "?" in s
            and any(re.fullmatch(verb, w) for w in words)
        ):
            words.insert(1, "ki")
    return " ".join(words)
