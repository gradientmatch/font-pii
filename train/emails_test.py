"""A name model on the e-mails of train/emails.py: the number of rules of the fourth learning step
is chosen on the held-back side.

    PYTHONPATH=src:. .venv/bin/python -m train.emails_test MODEL.json [--rules N [N ...]] [--side held|learn]

For each N the model keeps its first N rules and marks every e-mail of the side as the benchmark's
Python reference does (bench/detectors/ours.py): line by line, the details first, then the names.
The marks are scored as bench/score.py scores a set of names only.
"""
import argparse
import functools
import json
from pathlib import Path

from bench import score
from bench.detectors import ours
from pii_font import names, oracle
from train import emails


@functools.lru_cache(maxsize=None)
def side(held: bool):
    """(documents, their lines as (offset, line, details)). No model changes the details."""
    docs = emails.docs(held)
    return docs, [[(offset, line, [(a, b) for a, b, _ in oracle.find_spans(line)])
                   for offset, line in ours.lines(doc.text)] for doc in docs]


def _marks(model: names.Model, document) -> list:
    ranges = []
    for offset, line, details in document:
        ranges += [(offset + a, offset + b, "detail") for a, b in details]
        ranges += [(offset + a, offset + b, "name") for a, b in model.name_spans(line, details)]
    return score.merge(ranges)


def measure(model: dict, rules: int | None = None, held: bool = True) -> dict:
    """The scores of the model cut to its first `rules` rules (None: all) on one side."""
    used = model["rules"][:rules]
    tagger = names.Model(dict(model, rules=used))
    docs, lines = side(held)
    out = score.score_set(docs, [_marks(tagger, document) for document in lines], names_only=True)
    return {"rules": len(used), "f1": out["f1"], "recall": out["recall"], "precision": out["precision"],
            "names": out["core"], "hidden": out["hidden"], "part": out["part"], "missed": out["missed"],
            "right": out["right"], "false": out["false"], "false_per_1000": out["false_marks_per_1000_words"]}


HEADER = ("| rules |    F1 | recall | precision | hidden | in part | missed | right | false | false/1000 words |\n"
          "|------:|------:|-------:|----------:|-------:|--------:|-------:|------:|------:|-----------------:|")


def row(r: dict) -> str:
    return (f"| {r['rules']:5d} | {r['f1']:5.1%} | {r['recall']:6.1%} | {r['precision']:9.1%} | {r['hidden']:6d} "
            f"| {r['part']:7d} | {r['missed']:6d} | {r['right']:5d} | {r['false']:5d} "
            f"| {r['false_per_1000']:16.2f} |")


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("model", type=Path)
    parser.add_argument("--rules", type=int, nargs="+", help="default: all of the file's")
    parser.add_argument("--side", choices=("held", "learn"), default="held")
    args = parser.parse_args(argv)
    model = json.loads(args.model.read_text(encoding="utf-8"))
    held = args.side == "held"
    print(f"{args.side} side: {len(side(held)[0])} e-mails", flush=True)
    print(HEADER)
    for n in args.rules or [None]:
        print(row(measure(model, n, held)), flush=True)


if __name__ == "__main__":
    main()
