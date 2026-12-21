"""Train a trilingual word association model and positional Romanized spelling model."""

import csv
import json
import random
import re
import unicodedata
from collections import Counter, defaultdict
from itertools import combinations, product
from pathlib import Path
import duckdb

DATA = Path("../scratch/data-check")
LANGS = ("English", "Bengali", "Hindi")
PATTERNS = [
    r"[a-z]+",
    r"[\u0981-\u09e3\u09f0-\u09ff]+",
    r"[\u0900-\u0963\u0970-\u097f]+",
]


def tokenize(s, lang):
    return re.findall(PATTERNS[lang], unicodedata.normalize("NFC", s).lower())


def association(rows, a, b):
    # Score a pair by sentence-level Sørensen–Dice similarity. Require support
    # in both directions so frequent function words do not dominate the hints.
    left, right = Counter(), Counter()
    pairs = []
    for row in rows:
        x, y = row[a], row[b]
        left.update(x)
        right.update(y)
        pairs.append((x, y))
    links = Counter()
    for x, y in pairs:
        links.update(
            product([w for w in x if left[w] >= 5], [w for w in y if right[w] >= 5])
        )
    forward, reverse = {}, {}
    for (x, y), n in links.items():
        if n < 5 or len(x) < 2 or len(y) < 2:
            continue
        score = 2 * n / (left[x] + right[y])
        if score < 0.60:
            continue
        forward[x] = max(forward.get(x, (0, "")), (score, y))
        reverse[y] = max(reverse.get(y, (0, "")), (score, x))
    return {x: y for x, (_, y) in forward.items() if reverse[y][1] == x}


def spelling():
    with (DATA / "roman_candidates.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    counts = defaultdict(Counter)
    used = 0
    for r in rows:
        rom = tokenize(r["romanized_bn"], 0)
        bn = tokenize(r["bn"], 1)
        if len(rom) != len(bn) or not bn:
            continue
        used += 1
        for w, t in zip(rom, bn):
            if len(w) >= 3:
                counts[w][t] += 1
    mapping = {}
    for w, c in counts.items():
        t, n = c.most_common(1)[0]
        if n >= 4 and n >= 0.85 * sum(c.values()):
            mapping[w] = t
    return used, mapping


def train():
    raw = duckdb.read_parquet(str(DATA / "triples.parquet")).order("en").fetchall()
    records = [tuple(set(tokenize(s, i)) for i, s in enumerate(row)) for row in raw]
    random.Random(47).shuffle(records)
    test, train = records[:1000], records[1000:]
    tables = {k: {} for k in LANGS}
    metrics = {}
    for a, b in combinations(range(3), 2):
        mapping = association(train, a, b)
        for i, j, words in [
            (a, b, mapping),
            (b, a, {y: x for x, y in mapping.items()}),
        ]:
            tables[LANGS[j]].update(words)
            total = matched = present = 0
            for row in test:
                total += len(row[i])
                for x in row[i]:
                    if x in words:
                        matched += 1
                        present += words[x] in row[j]
            metrics[LANGS[i] + " to " + LANGS[j]] = dict(
                entries=len(words),
                word_types_per_sentence_total=total,
                hints=matched,
                found_in_reference=present,
            )
    used, spell = spelling()
    info = dict(
        triples_train=len(train),
        triples_test=len(test),
        directions=metrics,
        roman_train=used,
        spellings=len(spell),
    )
    Path("weights/words.json").write_text(
        json.dumps(dict(tables=tables, spell=spell), ensure_ascii=False, sort_keys=True)
    )
    Path("weights/word_report.json").write_text(json.dumps(info, indent=2))
    print(info)


if __name__ == "__main__":
    train()
