"""Conservative chat spelling recovery and explicitly labeled fragment glosses."""

import re
from tokenizer import LANG, source, clean

BASIC = {}
for line in """
hello hi hey namaste|Hello|नमस्ते|নমস্কার
i ami main|I|मैं|আমি
amar mera meri my|my|मेरा|আমার
you tum tumi|you|तुम|তুমি
tui|you|तू|তুই
amake mujhe me|me|मुझे|আমাকে
please|please|कृपया|দয়া করে
help madad|help|मदद|সাহায্য
water pani paani jol|water|पानी|জল
thanks dhanyavad shukriya|thanks|धन्यवाद|ধন্যবাদ
home bari ghar|home|घर|বাড়ি
office|office|दफ़्तर|অফিস
school|school|स्कूल|স্কুল
food khabar khana|food|खाना|খাবার
friend bondhu dost|friend|दोस्त|বন্ধু
now ekhon abhi|now|अभी|এখন
good bhalo accha|good|अच्छा|ভালো
book boi kitab|book|किताब|বই
today aaj|today|आज|আজ
sorry|sorry|माफ़ कीजिए|দুঃখিত
""".strip().splitlines():
    variants, *refs = line.split("|")
    for word in variants.split():
        BASIC[word] = refs


def repair(text, vocabulary):
    """Only collapse runs of 3+ letters if the candidate is a known word."""

    def shorten(m):
        original = m[0]
        if original.lower() in vocabulary:
            return original
        for replacement in (r"\1\1", r"\1"):
            candidate = re.sub(r"([a-z])\1{2,}", replacement, original.lower())
            if candidate in vocabulary:
                return candidate
        return original

    return re.sub(r"\b[a-zA-Z]+\b", shorten, text)


def hints(text, target, terms, model):
    i = LANG.index(target)
    table = model["tables"][target]
    found = []
    for raw in clean(text).split():
        w = source(raw)
        if w in BASIC:
            meaning = BASIC[w][i]
        elif w in terms:
            meaning = terms[w][i]
        elif w == "kal":
            continue
        else:
            meaning = table.get(raw)
            if not meaning and raw in model["spell"]:
                native = model["spell"][raw]
                meaning = native if target == "Bengali" else table.get(native)
        if meaning and meaning.casefold() != raw:
            found.append(f"{raw} → {meaning}")
    return "  ·  ".join(dict.fromkeys(found))
