"""Evaluate raw greedy outputs separately from the app's scope and confidence checks."""

from engine import Engine, meta, batch, torch, LANG
from fit import read
from pathlib import Path
import json, random
from sacrebleu.metrics import BLEU, CHRF


def evaluate():
    torch.set_num_threads(1)
    e = Engine()
    heldout = meta("validation")
    out = {}
    for i, lang in enumerate(LANG):
        exact = 0
        for start in range(0, len(heldout), 48):
            group = heldout[start : start + 48]
            x = batch([e.encode_chat(s, lang) for s, _ in group])
            seq, _ = e.chat.generate(x, 24)
            exact += sum(
                e.decode_chat(w) == ref[i] for w, (_, ref) in zip(seq.tolist(), group)
            )
        out[lang] = exact
    print("Chat exact matches on generated validation rows", out, flush=True)
    # Predefined fixed sample, including over-length examples. No sample-based training.
    items = random.Random(47).sample(list(read("test")), 100)
    predictions = []
    refs = []
    for i in range(0, len(items), 20):
        group = items[i : i + 20]
        x = batch([e.a.encode(s.lower())[:83] + [2] for s, _ in group])
        seq, _ = e.news.generate(x, 90)
        predictions.extend(
            e.b.decode([i for i in ids if i > 3]) for ids in seq.tolist()
        )
        refs.extend(y.lower() for _, y in group)
    metrics = {}
    for metric in [BLEU(), CHRF()]:
        score = metric.corpus_score(predictions, [refs])
        metrics[score.name] = {
            "score": round(score.score, 3),
            "signature": str(metric.get_signature()),
        }
    report = {
        "chat_checkpoint": meta("chat")["best_epoch"],
        "news_checkpoint": meta("news")["best_epoch"],
        "synthetic_validation_sources": len(heldout),
        "matches_per_language": out,
        "news_test_sample": len(items),
        "seed": 47,
        "raw_lowercase_news_scores": metrics,
    }
    print(report, flush=True)
    Path("evaluation.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    evaluate()
