"""What each limit costs: one training run per variant, scored on both development sets.

    PYTHONPATH=src:. .venv/bin/python -m train.limits            # all variants, four at a time
    PYTHONPATH=src:. .venv/bin/python -m train.limits classes64  # one variant

Results go to build/names/limits/<variant>.json. The shipped limits are "base"; the other
variants only measure and are never shipped.
"""
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from train import data, wordlist
from train.learn import Run

VARIANTS = {
    "base": {},
    "classes16": {"classes": 16},
    "classes64": {"classes": 64},
    "words10000": {"words": 10000, "train_words": 6500},
    "words40000": {"words": 40000, "train_words": 26000},
    "train_words10000": {"train_words": 10000},
    "train_words16000": {"train_words": 16000},
    "endings0": {"endings": 0},
    "endings100": {"endings": 100},
    "endings600": {"endings": 600},
    "window2": {"window": 2},
    "dropout0": {"dropout": 0.0},
    "dropout25": {"dropout": 0.25},
    "window4": {"window": 4},
    "us_only": {},
    "collapse_punct": {},
    "collapse_punct_us_only": {},
}
PARTS = ("dev", "dev_us")
US_DOCS = 45_000  # training documents before this number are the US rows of the file


def keep(arrays, wanted):
    """The arrays without the tokens where wanted is False."""
    before = np.concatenate([[0], np.cumsum(wanted)])
    seg = before[arrays["seg"]]
    seg = seg[np.concatenate([[True], np.diff(seg) > 0])]
    out = {key: arrays[key][wanted] for key in ("word", "shape", "label", "doc", "start", "end")}
    return dict(out, seg=seg.astype(np.int32))


def us_only(corpus):
    return dict(corpus, train=keep(corpus["train"], corpus["train"]["doc"] < US_DOCS))


def collapse(corpus):
    """A run of one repeated character (**, --, ##) becomes one token. Not what the spec says."""
    out = dict(corpus)
    for part in ("train", *data.PARTS):
        a = corpus[part]
        same = np.zeros(len(a["word"]), bool)
        same[1:] = (a["word"][1:] < 0) & (a["word"][1:] == a["word"][:-1]) & (a["start"][1:] == a["end"][:-1])
        same[a["seg"][:-1]] = False
        out[part] = keep(a, ~same)
    return out


CHANGES = {"us_only": us_only, "collapse_punct": collapse, "collapse_punct_us_only": lambda c: us_only(collapse(c))}
OUT = data.WORK / "limits"


def one(name: str):
    limits = wordlist.Limits(**{"rules": 1600, **VARIANTS[name]})
    run = Run("limit-" + name, limits, change=CHANGES.get(name))
    result = {}
    for n in (200, 400, 800, 1600):
        words, rules, endings, size = run.size(n)
        result[n] = {"words": words, "rules": rules, "endings": endings, "bytes": size,
                     "scores": run.scores(n, PARTS)}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(result))


def table() -> str:
    lines = ["| variant | rules | bytes | dev P | dev R | dev F1 | dev_us P | dev_us R | dev_us F1 | dev_us unseen recall |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for name in VARIANTS:
        path = OUT / f"{name}.json"
        if not path.exists():
            continue
        result = json.loads(path.read_text())
        for n in ("200", "400", "800", "1600") if name == "base" else ("800",):
            r = result[n]
            a, b = r["scores"]["dev"], r["scores"]["dev_us"]
            lines.append(
                f"| {name} | {r['rules']} | {r['bytes']:,} | {a['precision']:.1%} | {a['recall']:.1%} | {a['f1']:.1%} "
                f"| {b['precision']:.1%} | {b['recall']:.1%} | {b['f1']:.1%} | {b['unseen_recall']:.1%} |"
            )
    return "\n".join(lines)


if __name__ == "__main__":
    if sys.argv[1:] == ["table"]:
        print(table())
    elif len(sys.argv) == 2:
        one(sys.argv[1])
    else:
        data.cache()
        from train.learn import compile_learner

        compile_learner()

        def launch(name):
            with open(data.WORK / f"limit-{name}.log", "w") as log:
                code = subprocess.run([sys.executable, "-m", "train.limits", name], stdout=log, stderr=log).returncode
            print(name, "exit", code, flush=True)

        with ThreadPoolExecutor(4) as pool:
            list(pool.map(launch, sys.argv[1:] or VARIANTS))
        print(table())
