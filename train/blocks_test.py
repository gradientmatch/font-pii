"""A name model on made signature and notice blocks (train/blocks.py), line by line as the font
reads them.

    PYTHONPATH=src:. .venv/bin/python -m train.blocks_test                    # the shipped model
    PYTHONPATH=src:. .venv/bin/python -m train.blocks_test --model m.json --examples 30

A name is a person's name, with its words (given names and surname; initials, honorifics and
suffixes are not counted). Hidden whole: every letter of its words is covered; missed: none is. A
wrong mark is a marked span that touches no letter of a name, counted per 1,000 words of the lines
it can stand on: with the lines without a person on their own. Every layout has as many lines with
a person as without. Half of the lines use labels, titles, company forms, separators and frames
held back from training.
"""
import argparse
import multiprocessing
import random
import re

from pii_font import names
from train import blocks, data

PER_LAYOUT = 1600
SEED = 11
_model = None


def _load(path):
    global _model
    _model = names.Model.load(path)


def _spans(line):
    return _model.name_spans(line, data.taken_spans(line))


def _empty():
    return {"lines": 0, "names": 0, "whole": 0, "part": 0, "missed": 0, "words": 0, "wrong": 0,
            "clean_words": 0, "clean_wrong": 0}


def measure(path=names.MODEL_PATH, per_layout: int = PER_LAYOUT, seed: int = SEED, examples: int = 0,
            show=print) -> dict:
    cases = blocks.measure_lines(per_layout, seed)
    with multiprocessing.Pool(initializer=_load, initargs=(path,)) as pool:
        predicted = pool.map(_spans, [c[2] for c in cases], chunksize=256)
    model = names.Model.load(path)
    totals: dict[str, dict] = {}
    missed, wrong = [], []
    for (layout, held, line, persons), got in zip(cases, predicted):
        side = "held" if held else "trained"
        keys = ["all", layout, f"{side} wording"]
        covered = {i for a, b in got for i in range(a, b)}
        letters = {i for _, spans in persons for a, b in spans for i in range(a, b) if line[i].isalpha()}
        false = [(a, b) for a, b in got if not letters.intersection(range(a, b))]
        words = len(line.split())
        for key in keys:
            t = totals.setdefault(key, _empty())
            t["lines"] += 1
            t["words"] += words
            t["wrong"] += len(false)
            if not persons:
                t["clean_words"] += words
                t["clean_wrong"] += len(false)
        if false:
            wrong.append((layout, line, [line[a:b] for a, b in false]))
        for form, spans in persons:
            inside = [i for a, b in spans for i in range(a, b) if line[i].isalpha()]
            hit = sum(i in covered for i in inside)
            outcome = "whole" if hit == len(inside) else "part" if hit else "missed"
            unlisted = any(names.fold(w) not in model.classes
                           for a, b in spans for w in re.findall(r"[^\W\d_]{2,}", line[a:b]))
            if outcome != "whole":
                missed.append((layout, line, [line[a:b] for a, b in spans], [line[a:b] for a, b in got]))
            for key in [*keys, f"form {form}", f"{side} {layout}", *(["unlisted word"] if unlisted else [])]:
                t = totals.setdefault(key, _empty())
                t["names"] += 1
                t[outcome] += 1
    order = ["all", "held wording", "trained wording", "unlisted word", *blocks.LAYOUTS,
             *(f"form {f}" for f in blocks.FORMS)]
    show(f"{'':18} {'names':>6} {'whole':>6} {'part':>5} {'missed':>6} {'whole%':>7} {'missed%':>7} "
         f"{'wrong':>6} {'/1000':>6} | no person: {'wrong':>5} {'/1000':>6}")
    for key in order:
        t = totals.get(key)
        if not t:
            continue
        n = max(t["names"], 1)
        t["missed_share"] = t["missed"] / n
        t["whole_share"] = t["whole"] / n
        row = f"{key:18} {t['names']:6} {t['whole']:6} {t['part']:5} {t['missed']:6} {t['whole_share']:7.1%} " \
              f"{t['missed_share']:7.1%}"
        if t["words"]:
            t["per_1000"] = 1000 * t["wrong"] / t["words"]
            t["clean_per_1000"] = 1000 * t["clean_wrong"] / max(t["clean_words"], 1)
            row += f" {t['wrong']:6} {t['per_1000']:6.2f} |            {t['clean_wrong']:5} {t['clean_per_1000']:6.2f}"
        show(row)
    if examples:
        rng = random.Random(seed)
        for title, items in (("not hidden whole", missed), ("wrong marks", wrong)):
            show(f"-- {title} ({len(items)} lines)")
            for item in rng.sample(items, min(examples, len(items))):
                show("   " + " ".join(repr(x) if i else f"{x:10}" for i, x in enumerate(item)))
    return totals


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=names.MODEL_PATH)
    parser.add_argument("--lines", type=int, default=PER_LAYOUT, help="per layout, with and without a person")
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--examples", type=int, default=0)
    args = parser.parse_args()
    measure(args.model, args.lines, args.seed, args.examples)
