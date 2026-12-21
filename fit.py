import csv, random, time, math, json, re, unicodedata, sys, os
from pathlib import Path
import torch
import sentencepiece as sp
from model import Translator, batch
from torch.nn.functional import cross_entropy


def norm(x):
    return " ".join(
        re.findall(
            "[a-z]+|[\u0900-\u0963\u0970-\u097f]+",
            unicodedata.normalize("NFC", x.lower()),
        )
    )


def read(split):
    with open("../scratch/MT_" + split + ".csv", encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            yield r["Sentences"].strip(), r["Annotator_1_en_translation"].strip()


def news():
    seen = {norm(x) for x, _ in read("test")}
    data = []
    for x, y in read("train"):
        key = norm(x)
        if key in seen or not key or not re.search("[a-z]", y.lower()):
            continue
        seen.add(key)
        data.append((x.lower(), y.lower()))
    random.shuffle(data)
    train = data[500:]
    for i, (name, n) in enumerate([("source", 3200), ("target", 1536)]):
        sp.SentencePieceTrainer.train(
            sentence_iterator=(r[i] for r in train),
            model_prefix="weights/" + name,
            vocab_size=n,
            model_type="bpe",
            character_coverage=0.9995,
            pad_id=0,
            bos_id=1,
            eos_id=2,
            unk_id=3,
            num_threads=2,
            shuffle_input_sentence=False,
            minloglevel=2,
        )
    a, b = [
        sp.SentencePieceProcessor(model_file="weights/" + name + ".model")
        for name in ("source", "target")
    ]

    def convert(data):
        rows = [(a.encode(x) + [2], [1] + b.encode(y) + [2]) for x, y in data]
        return [r for r in rows if max(map(len, r)) <= 84]

    return convert(train), convert(data[:500]), [len(a), len(b), 96, 2]


def run(task, epochs):
    torch.set_num_threads(2)
    torch.manual_seed(47)
    random.seed(47)
    if task == "news":
        train, valid, config = news()
    elif task == "chat":
        from dialogs import prepare

        train, valid, config = prepare()
    else:
        raise ValueError(task)
    net = Translator(*config)
    report = {
        "task": task,
        "train": len(train),
        "validation": len(valid),
        "config": config,
        "seed": 47,
        "parameters": sum(p.numel() for p in net.parameters()),
        "epochs": [],
    }
    print(report, flush=True)
    opt = torch.optim.AdamW(
        net.parameters(), lr=0.001, betas=(0.9, 0.98), weight_decay=0.001, fused=True
    )

    def batches(data):
        ordered = sorted(data, key=lambda r: (len(r[1]) // 5, len(r[0]) // 10))
        bs = 64 if task == "news" else 96
        return [ordered[i : i + bs] for i in range(0, len(data), bs)]

    best = math.inf
    step = 0
    t0 = time.monotonic()
    for epoch in range(1, epochs + 1):
        losses = []
        random.shuffle(train)
        chunks = batches(train)
        random.shuffle(chunks)
        for mode, items in [("train", chunks), ("validation", batches(valid))]:
            net.train(mode == "train")
            total = count = 0
            with torch.set_grad_enabled(net.training):
                for rows in items:
                    x, y = map(batch, zip(*rows))
                    logits = net(x, y[:, :-1])
                    gold = y[:, 1:].flatten()
                    loss = cross_entropy(logits.flatten(0, 1), gold, ignore_index=0)
                    n = int(gold.ne(0).sum())
                    total += float(loss.detach()) * n
                    count += n
                    if not net.training:
                        continue
                    step += 1
                    warm = 180 if task == "news" else 120
                    lr = 0.0025 * min(step / warm, (warm / step) ** 0.5)
                    opt.param_groups[0]["lr"] = lr
                    opt.zero_grad(set_to_none=True)
                    loss.backward()
                    torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
                    opt.step()
                    if step % 100 == 0:
                        print(
                            step,
                            round(total / count, 3),
                            round(time.monotonic() - t0, 2),
                            flush=True,
                        )
            losses.append(round(total / count, 5))
        report["epochs"].append(
            dict(epoch=epoch, train_loss=losses[0], val_loss=losses[1])
        )
        if losses[1] < best:
            best = losses[1]
            report["best_epoch"] = epoch
            path = "weights/" + task + ".pt"
            torch.save(net.state_dict(), path + ".tmp")
            os.replace(path + ".tmp", path)
        print(report["epochs"][-1], flush=True)
        Path("weights/" + task + ".json").write_text(json.dumps(report, indent=2))
        if epoch - report["best_epoch"] >= 3:
            break


if __name__ == "__main__":
    run(sys.argv[1], int(sys.argv[2]))
