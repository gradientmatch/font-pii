"""A name model on made form pages (train/forms.py), line by line as the font reads them.

    PYTHONPATH=src:. .venv/bin/python -m train.forms_test                    # the shipped model
    PYTHONPATH=src:. .venv/bin/python -m train.forms_test --model m.json --examples 30

A name is a person's name, with its words (first and last name; an initial and an honorific are
not counted). Hidden whole: every letter of its words is covered; missed: none is. A wrong mark is
a marked span that touches no letter of a name, counted per 1,000 words of the lines it can stand
on: with the lines without a person on their own. Every layout has as many lines with a person as
without. Half of the lines use labels, values and frames held back from training.

"2+ fields" are the lines with two or more fields: the layout "multi" and every other line that
holds two or more labels with a colon.
"""
import argparse
import multiprocessing
import re

from pii_font import names
from train import data, forms

PER_LAYOUT = 1500
SEED = 11
_model = None


def _load(path):
    global _model
    _model = names.Model.load(path)


def _spans(line):
    return _model.name_spans(line, data.taken_spans(line))


def people(line: str, spans):
    """The name words grouped by person: words joined by a space, an initial or a comma."""
    out = []
    for a, b in spans:
        if out and re.fullmatch(r" (?:[A-Z]\.? )?|, ", line[out[-1][-1][1]:a]):
            out[-1].append((a, b))
        else:
            out.append([(a, b)])
    return out


def _empty():
    return {"lines": 0, "names": 0, "whole": 0, "part": 0, "missed": 0, "words": 0, "wrong": 0,
            "clean_words": 0, "clean_wrong": 0}


def measure(path=names.MODEL_PATH, per_layout: int = PER_LAYOUT, seed: int = SEED, examples: int = 0,
            show=print) -> dict:
    cases = forms.measure_lines(per_layout, seed)
    with multiprocessing.Pool(initializer=_load, initargs=(path,)) as pool:
        predicted = pool.map(_spans, [c[3] for c in cases], chunksize=256)
    model = names.Model.load(path)
    totals: dict[str, dict] = {}
    missed, wrong = [], []
    for (layout, kind, held, line, gold), got in zip(cases, predicted):
        keys = ["all", layout, f"page {kind}", "held labels" if held else "trained labels"]
        if layout == "multi" or line.count(":") >= 2:
            keys.append("2+ fields")
        covered = {i for a, b in got for i in range(a, b)}
        letters = {i for a, b in gold for i in range(a, b) if line[i].isalpha()}
        false = [(a, b) for a, b in got if not letters.intersection(range(a, b))]
        tallies = []
        for person in people(line, gold):
            inside = [i for a, b in person for i in range(a, b) if line[i].isalpha()]
            hit = sum(i in covered for i in inside)
            outcome = "whole" if hit == len(inside) else "part" if hit else "missed"
            unlisted = any(names.fold(w) not in model.classes
                           for a, b in person for w in re.findall(r"[^\W\d_]{2,}", line[a:b]))
            tallies.append((outcome, unlisted))
            if outcome != "whole":
                missed.append((layout, line, [line[a:b] for a, b in person], [line[a:b] for a, b in got]))
        if false:
            wrong.append((layout, line, [line[a:b] for a, b in false]))
        words = len(line.split())
        for key in keys:
            for name in (key, *(["unlisted word"] if any(u for _, u in tallies) and key == "all" else [])):
                t = totals.setdefault(name, _empty())
                if name == "unlisted word":
                    for outcome, unlisted in tallies:
                        if unlisted:
                            t["names"] += 1
                            t[outcome] += 1
                    continue
                t["lines"] += 1
                t["words"] += words
                t["wrong"] += len(false)
                if not gold:
                    t["clean_words"] += words
                    t["clean_wrong"] += len(false)
                for outcome, _ in tallies:
                    t["names"] += 1
                    t[outcome] += 1
    order = ["all", *forms.LAYOUTS, "2+ fields", "held labels", "trained labels", "unlisted word",
             *(f"page {k}" for k in forms.KINDS)]
    show(f"{'':18} {'names':>6} {'whole':>6} {'part':>5} {'missed':>6} {'whole%':>7} {'missed%':>7} "
         f"{'wrong':>6} {'/1000':>6} | no person: {'wrong':>5} {'/1000':>6}")
    for key in order:
        t = totals.get(key)
        if not t:
            continue
        n = max(t["names"], 1)
        t["missed_share"] = t["missed"] / n
        t["whole_share"] = t["whole"] / n
        t["per_1000"] = 1000 * t["wrong"] / max(t["words"], 1)
        t["clean_per_1000"] = 1000 * t["clean_wrong"] / max(t["clean_words"], 1)
        show(f"{key:18} {t['names']:6} {t['whole']:6} {t['part']:5} {t['missed']:6} {t['whole_share']:7.1%} "
             f"{t['missed_share']:7.1%} {t['wrong']:6} {t['per_1000']:6.2f} | "
             f"           {t['clean_wrong']:5} {t['clean_per_1000']:6.2f}")
    if examples:
        import random

        rng = random.Random(seed)
        for title, items in (("not hidden whole", missed), ("wrong marks", wrong)):
            show(f"-- {title} ({len(items)} lines)")
            for item in rng.sample(items, min(examples, len(items))):
                show("   " + " ".join(repr(x) if i else f"{x:12}" for i, x in enumerate(item)))
    return totals


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=names.MODEL_PATH)
    parser.add_argument("--lines", type=int, default=PER_LAYOUT, help="per layout, with and without a person")
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--examples", type=int, default=0)
    args = parser.parse_args()
    measure(args.model, args.lines, args.seed, args.examples)
