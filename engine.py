"""Offline translation. Only project-trained weights and vocabulary are read."""

import json, re
from pathlib import Path
import torch, sentencepiece
from tokenizer import source, LANG, clean
from spelling import hints, repair
from model import Translator, batch


def meta(task):
    return json.loads(Path("weights", task + ".json").read_text())


def load(task):
    net = Translator(*meta(task)["config"])
    net.load_state_dict(
        torch.load("weights/" + task + ".pt", map_location="cpu", weights_only=True)
    )
    return net.eval()


def finish(s, lang):
    s = s.replace(" ?", "?").strip()
    if not s:
        return s
    s = s[0].upper() + s[1:]
    return s if s[-1] in "?!।." else s + ("।" if lang in ["Hindi", "Bengali"] else ".")


CLOCK = re.compile(r"(?<!\w)\d{1,2}(?::\d\d)?(?:\s?[aApP][mM])?(?!\w)")
PROTECTED = re.compile(r"https?://\S+|[\w.+-]+@[\w.-]+|[@#]\w+")


class Engine:
    def __init__(self):
        self.chat = load("chat")
        self.news = load("news")
        self.vocab = meta("vocab")
        domain = meta("domain")
        self.edges = set(map(tuple, domain["edges"]))
        self.terms = domain["terms"]
        self.word_model = meta("words")
        self.index = {w: i for i, w in enumerate(self.vocab)}
        self.a, self.b = [
            sentencepiece.SentencePieceProcessor(model_file="weights/" + n + ".model")
            for n in ("source", "target")
        ]
        self.lex = json.loads(Path("lexicon.json").read_text())["lexicon"]

    def encode_chat(self, s, target):
        return (
            [self.index["@" + target]]
            + [self.index.get(w, 3) for w in source(s).split()]
            + [2]
        )

    def decode_chat(self, seq):
        words = []
        for i in seq:
            if i == 2:
                break
            if i >= 4:
                words.append(self.vocab[i])
        return " ".join(words)

    def render(self, s, target):
        repaired = repair(s, self.index)
        text, mode, note = self._render(repaired, target)
        if mode == "Outside coverage":
            return s, mode, note
        if repaired != s:
            note = ("Repeated letters were shortened. " + note).strip()
        return text, mode, note

    def _render(self, s, target):
        # Split a leading greeting only if the rest forms a supported sentence.
        greeting = re.fullmatch(r"(hi|hey|hello|namaste)\s+(.+)", s, re.I)
        if greeting and not re.match(r"(hi|hey|hello|namaste)\b", greeting[2], re.I):
            tail, kind, note = self._render(greeting[2], target)
            if kind in {"Conversation", "Name pattern"}:
                head = self._render(greeting[1], target)[0]
                return f"{head} {tail}", kind, note
        intro = re.fullmatch(
            r"(?:my name is|amar (?:naam|nam)|আমার নাম|mera (?:naam|nam)|मेरा नाम)\s+([A-Za-zঀ-৿ऀ-ॣ]+?)(?:\s+(?:hai|है))?[.!।]?",
            s,
            re.I,
        )
        if intro:
            name = intro[1]
            result = {
                "English": f"My name is {name}.",
                "Bengali": f"আমার নাম {name}।",
                "Hindi": f"मेरा नाम {name} है।",
            }
            return result[target], "Name pattern", ""
        if clean(s) in {"আপনি কেমন আছেন", "apni kemon achen", "aap kaise ho"}:
            s = "aap kaise hain"
        s = re.sub(r"(?i)^i['’]m\s+", "I am ", s)
        clocks = CLOCK.findall(s)
        words = CLOCK.sub("<time>", s)
        words = re.sub(r"(?<!\w)मीटिंग(?!\w)", "meeting", words)
        key = source(words)
        if key in self.terms:
            return self.terms[key][LANG.index(target)], "Glossary", ""
        if key == "kal":
            return s, "Ambiguous", "Add a verb to distinguish yesterday from tomorrow."
        if any(a == b for a, b in zip(key.split(), key.split()[1:])):
            return self.fragment(s, target, "Repeated words make the sentence unclear.")
        ws = ["<s>"] + key.split() + ["</s>"]
        unseen = sum(pair not in self.edges for pair in zip(ws, ws[1:]))
        ids = self.encode_chat(words, target)
        if (
            len(ids) > 2
            and unseen <= (len(ids) - 1) // 6
            and 3 not in ids
            and len(ids) <= 19
            and len(clocks) <= 1
        ):
            out, score = self.chat.generate(batch([ids]), 24)
            result = self.decode_chat(out[0].tolist())
            if (
                score.item() >= 0.68
                and 2 in out[0]
                and result
                and result.count("<time>") == len(clocks)
                and not result.startswith("@")
            ):
                if clocks:
                    result = result.replace("<time>", clocks[0])
                note = ""
                if target == "English" and re.fullmatch(
                    r"(?:tui|tumi) (?:ki )?chinb[ie](?: na)?", key
                ):
                    note = "The Bengali leaves the object unstated. “Them” assumes you mean a person."
                return finish(result, target), "Conversation", note
        if (
            target == "English"
            and re.search("[\u0904-\u0939]", s)
            and not re.search("[ঀ-৿]", s)
            and len(s.split()) >= 5
        ):
            tokens = self.a.encode(s.lower()) + [2]
            if len(tokens) <= 84:
                seq, score = self.news.generate(
                    batch([tokens]), min(100, int(len(tokens) * 1.6) + 10)
                )
                ids = seq[0].tolist()
                draft = self.b.decode([i for i in ids if i > 3])
                t = draft.split()
                if (
                    2 in ids
                    and t
                    and score.item() > 0.42
                    and len(set(t)) / len(t) > 0.60
                    and not any(d not in draft for d in re.findall(r"\d+", s))
                    and len(t) >= 0.42 * len(s.split())
                    and len(t) <= 2.2 * len(s.split())
                ):
                    return (
                        finish(draft, target),
                        "Hindi–English",
                        "Experimental draft. Check meaning, names and dates.",
                    )
            # Keep uncertain text visible. A gloss is deliberately separated from a sentence translation.
            mapped = []

            def lookup(m):
                term = m[0]
                item = self.lex.get(term)
                if item and item[1] > 0.45 and item[2] >= 5:
                    mapped.append(term)
                    return item[0]
                return term

            gloss = re.sub("[\u0900-\u0963]+", lookup, s)
            if mapped:
                return (
                    gloss,
                    "Word hints",
                    "Partial word hints only. Untranslated words are left in place.",
                )
        return self.fragment(s, target)

    def fragment(self, s, target, reason=""):
        gloss = hints(s, target, self.terms, self.word_model)
        if gloss:
            return (
                gloss,
                "Word hints",
                (
                    reason + " Individual meanings only. Try a complete sentence."
                ).strip(),
            )
        return (
            s,
            "Outside coverage",
            "This part is outside the training coverage. The original text is shown.",
        )

    def translate(self, s, target):
        if target not in LANG:
            raise ValueError("Choose a supported language.")
        if not s.strip() or len(s) > 500:
            raise ValueError("Enter 1–500 characters.")
        parts = []
        types = []
        notes = []
        for segment in re.split("(" + PROTECTED.pattern + ")", s):
            if PROTECTED.fullmatch(segment):
                parts.append(segment)
                continue
            for phrase in re.split(r"(?<=[.!?।,])\s+|\n+", segment):
                if not phrase.strip():
                    continue
                if len(parts) >= 16:
                    raise ValueError("Try fewer sentences at once.")
                text, model, note = self.render(phrase.strip(), target)
                parts.append(text)
                types.append(model)
                if note:
                    notes.append(note)
        if not types:
            raise ValueError("Enter some words to translate.")
        return dict(
            output=" ".join(parts),
            model=" + ".join(dict.fromkeys(types)),
            note=" ".join(dict.fromkeys(notes)),
        )
