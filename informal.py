"""Bangla future forms for two levels of familiarity. Used during training only."""

# Romanized, familiar Bengali, more intimate Bengali, Hindi endings are explicit.
SUBJECTS = [("tui", "তুই", "तू"), ("tumi", "তুমি", "तुम")]
OBJECTS = [
    ("", "them", "", ""),
    ("amake", "me", "আমাকে", "मुझे"),
    ("oke", "them", "ওকে", "उसे"),
    ("take", "them", "তাকে", "उसे"),
    ("amader", "us", "আমাদের", "हमें"),
    ("oder", "them", "ওদের", "उन्हें"),
    ("eta", "it", "এটা", "इसे"),
]
FORMS = [
    ("recognize", ("chinbi", "চিনবি", "पहचानेगा"), ("chinbe", "চিনবে", "पहचानोगे")),
    ("understand", ("bujhbi", "বুঝবি", "समझेगा"), ("bujhbe", "বুঝবে", "समझोगे")),
    ("see", ("dekhbi", "দেখবি", "देखेगा"), ("dekhbe", "দেখবে", "देखोगे")),
    ("come", ("ashbi", "আসবি", "आएगा"), ("ashbe", "আসবে", "आओगे")),
    ("go", ("jabi", "যাবি", "जाएगा"), ("jabe", "যাবে", "जाओगे")),
]


def examples():
    for i, (who, subject, hsubject) in enumerate(SUBJECTS):
        for en, *forms in FORMS:
            verb, bverb, hverb = forms[i]
            for obj, pronoun, bobj, hobj in (
                OBJECTS[:1] if en in ("come", "go") else OBJECTS
            ):
                if not obj and en != "recognize":
                    pronoun = "it" if en == "see" else ""
                for neg in (True, False):
                    for ask in (False, True):
                        start = (
                            ("Won’t you" if neg else "Will you")
                            if ask
                            else ("You won’t" if neg else "You will")
                        )
                        refs = [
                            [start, en, pronoun],
                            [
                                "क्या" if ask else "",
                                hsubject,
                                hobj,
                                "नहीं" if neg else "",
                                hverb,
                            ],
                            [
                                subject,
                                "কি" if ask else "",
                                bobj,
                                bverb,
                                "না" if neg else "",
                            ],
                        ]
                        targets = [
                            " ".join(filter(None, row)) + (" ?" if ask else "")
                            for row in refs
                        ]
                        inputs = [
                            who,
                            "ki" if ask else "",
                            obj,
                            verb,
                            "na" if neg else "",
                        ]
                        yield " ".join(filter(None, inputs)), targets
