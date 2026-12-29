"""How much made-up training text to use, measured on the development sets.

    PYTHONPATH=src:. .venv/bin/python -m train.shares 0:0 30:30    # replaced %:everyday thousands
    PYTHONPATH=src:. .venv/bin/python -m train.shares table

Each run is stored in build/names/shares/<replaced>-<everyday>.json.
"""
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from pii_font import names
from train import augment, data, evaluate, learn, wordlist
from train.learn import Run
from train.scoring import score

OUT = data.WORK / "shares"
PARTS = ("templates", *data.PARTS)
COUNTS = (200, 300, 400, 500, 600, 700, 800)


def one(replaced: int, everyday: int):
    run = Run(f"share-{replaced}-{everyday}", wordlist.Limits(),
              change=lambda c: augment.add(c, replaced / 100, everyday * 1000))
    result = {}
    texts, gold = augment.template_dev()
    for n in COUNTS:
        words, rules, endings, size = run.size(n)
        scores = run.scores(n)
        model = names.Model(dict(run.model, rules=run.rules[:n]))
        scores["templates"] = score(texts, gold, evaluate.tagger_spans(model, texts), learn.unseen_in(run.corpus))
        result[n] = {"rules": rules, "bytes": size, "scores": scores}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{replaced}-{everyday}.json").write_text(json.dumps(result))


def table(counts=("800",)) -> str:
    lines = ["| replaced | everyday lines | rules | " + " | ".join(f"{p} P / R / F1 | {p} unseen | {p} false/1000" for p in PARTS) + " |",
             "|---" * (3 + 3 * len(PARTS)) + "|"]
    for path in sorted(OUT.glob("*.json"), key=lambda p: [int(x) for x in p.stem.split("-")]):
        replaced, everyday = path.stem.split("-")
        result = json.loads(path.read_text())
        for n in counts:
            r = result[n]
            cells = []
            for part in PARTS:
                s = r["scores"][part]
                cells.append(f"{100 * s['precision']:.1f} / {100 * s['recall']:.1f} / {100 * s['f1']:.1f} "
                             f"| {100 * s['unseen_recall']:.1f} | {s['false_per_1000']:.2f}")
            lines.append(f"| {replaced}% | {everyday},000 | {r['rules']} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["table"]:
        print(table(args[1:] or ("800",)))
    elif args[:1] == ["one"]:
        one(int(args[1]), int(args[2]))
    else:
        augment.cache(data.cache())
        from train.learn import compile_learner

        compile_learner()

        def launch(pair):
            replaced, everyday = pair.split(":")
            with open(data.WORK / f"share-{replaced}-{everyday}.log", "w") as log:
                code = subprocess.run([sys.executable, "-m", "train.shares", "one", replaced, everyday],
                                      stdout=log, stderr=log).returncode
            print(pair, "exit", code, flush=True)

        with ThreadPoolExecutor(4) as pool:
            list(pool.map(launch, args))
        print(table())
