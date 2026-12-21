"""Fit a bilingual lexicon using five IBM Model 1-style EM passes on sentence-level word sets."""

from pathlib import Path
from collections import Counter
import csv, json, re, unicodedata, urllib.request, array
import numpy as np

rev = "f02e16a1a513cdf29cfaf20b19c007dd89d8083a"
data = Path(__file__).resolve().parent.parent / "scratch"
data.mkdir(exist_ok=True)


def read(split):
    name = f"MT_{split}.csv"
    path = data / name
    if not path.exists():
        urllib.request.urlretrieve(
            f"https://raw.githubusercontent.com/lingo-iitgn/COMI-LINGUA/{rev}/{name}",
            path,
        )
    with path.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            yield row["Sentences"].strip(), row["Annotator_1_en_translation"].strip()


def words(s):
    return re.findall(
        "[a-z]+|[\u0900-\u0963\u0970-\u097f]+", unicodedata.normalize("NFC", s.lower())
    )


test = list(read("test"))
blocked = {" ".join(words(s)) for s, _ in test}
seen = set()
src = {}
tgt = {}
freq = Counter()
lengths = array.array("I")
links = array.array("Q")
for s, t in read("train"):
    key = " ".join(words(s))
    if key in blocked or key in seen or not key:
        continue
    a = list(dict.fromkeys(words(s)))
    b = list(dict.fromkeys(x for x in words(t) if x.isascii()))
    if not b:
        continue
    seen.add(key)
    freq.update(a)
    ii = [src.setdefault(x, len(src)) << 32 for x in a]
    for y in b:
        j = tgt.setdefault(y, len(tgt))
        lengths.append(len(ii))
        links.extend(i + j for i in ii)
print("Pairs", len(seen), "Links", len(links), flush=True)
keys, idx = np.unique(np.asarray(links), return_inverse=True)
idx = idx.astype("int32").reshape(-1)
del links
ix = (keys >> 32).astype("int32")
start = np.cumsum(np.r_[0, np.asarray(lengths)[:-1]], dtype=np.int64)
p = np.ones(len(keys))
for epoch in range(5):
    v = p[idx]
    v /= np.repeat(np.add.reduceat(v, start), lengths)
    p = np.bincount(idx, weights=v)
    p /= np.bincount(ix, weights=p)[ix]
    print("Pass", epoch + 1, flush=True)
a = list(src)
b = list(tgt)
lex = {}
for k in np.flatnonzero(p >= 0.25):
    x = a[ix[k]]
    if x.isascii() or freq[x] < 3:
        continue
    if x not in lex or p[k] > lex[x][1]:
        lex[x] = [b[int(keys[k]) & 0xFFFFFFFF], float(p[k]), freq[x]]
total = covered = present = 0
for s, t in test:
    ref = set(words(t))
    for w in words(s):
        if w.isascii():
            continue
        total += 1
        if w in lex:
            covered += 1
            present += int(lex[w][0] in ref)
summary = dict(
    revision=rev,
    train=len(seen),
    test=len(test),
    entries=len(lex),
    tokens=total,
    covered=covered,
    referencePresence=present,
)
print(summary)
Path("lexicon.json").write_text(
    json.dumps(dict(summary=summary, lexicon=lex), ensure_ascii=False)
)
