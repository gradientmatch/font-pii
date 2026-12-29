"""A name model on the development parts of the legal and business text (train/legal.py).

    PYTHONPATH=src:. .venv/bin/python -m train.legal_test                  # the shipped model
    PYTHONPATH=src:. .venv/bin/python -m train.legal_test --model m.json --marks 100
    PYTHONPATH=src:. .venv/bin/python -m train.legal_test --existing       # the older measures too

TAB development judgments: persons found, missed and wrong (exact ends), the share of name
characters hidden, wrong marks per 1,000 words, and the share of mentions hidden whole.
CUAD development contracts (no labels): name marks per 1,000 words, marks that are a defined term
of their own contract, marks that are a word in capitals inside a line that is all capitals, the
names behind "/s/" or "Name:" that are hidden whole, and marks drawn at random with their lines, to judge by eye.
--existing: every development set of names used before (train/data.py).
--held-templates: the held-back legal templates (train/augment.py).
"""
import argparse
import multiprocessing
import random
import re

from pii_font import names
from train import augment, data, legal
from train.scoring import merge_gold, score

SEED = 1  # of the marks drawn for reading
_model = None
# A guard for the right marks on the contracts, which have no labels: two or three capitalised words
# behind "/s/" or "Name:" are nearly always a person.
_SIGNED = re.compile(r"(?:/s/|\bName:)[ \t]*([A-Z][a-z]+(?: [A-Z]\.)? [A-Z][a-z]+)(?![^\W\d_])")
_NOT_SIGNED = {"Title", "Name", "Its", "By", "Date"}


def _load(path):
    global _model
    _model = names.Model.load(path)


def _spans(job):
    """Name spans of one document. A width: the document is wrapped."""
    text, width = job
    out = []
    for offset, line in data.lines(text, width):
        out += [(offset + a, offset + b) for a, b in _model.name_spans(line, data.taken_spans(line))]
    return out


def tab(pool) -> dict:
    rows = legal.tab_documents(dev=True)
    predicted = pool.map(_spans, [(r["text"], None) for r in rows])
    gold, got, hidden = [], [], {"DIRECT": [0, 0], "other": [0, 0]}
    for row, spans in zip(rows, predicted):
        found, ignored, kinds = legal.tab_persons(row)
        gold.append(found)
        got.append([(a, b) for a, b in spans
                    if (a, b) in found or not any(a < y and x < b for x, y in ignored)])
        covered = {i for a, b in spans for i in range(a, b)}
        for a, b in found:
            tally = hidden["DIRECT" if kinds[a, b] == "DIRECT" else "other"]
            tally[0] += all(i in covered for i in range(a, b) if row["text"][i].isalpha())
            tally[1] += 1
    out = score([r["text"] for r in rows], gold, got)
    out["documents"] = len(rows)
    out["whole"] = {k: (a, b) for k, (a, b) in hidden.items()}
    return out


def _contract(job):
    """(words, marks, signed) of one contract; signed is [hidden whole, all] for _SIGNED; a mark is (text, defined term, capitals in capitals, shown)."""
    title, text = job
    terms = legal.defined_terms(text)
    marks, signed = [], [0, 0]
    for _, line in data.lines(text):
        spans = _model.name_spans(line, data.taken_spans(line))
        covered = {i for a, b in spans for i in range(a, b)}
        for m in _SIGNED.finditer(line):
            if not _NOT_SIGNED.intersection(m.group(1).split()):
                signed[0] += all(i in covered for i in range(*m.span(1)) if line[i].isalpha())
                signed[1] += 1
        for a, b in spans:
            value = line[a:b]
            folded = " ".join(value.split()).casefold()
            letters = [c for c in line if c.isalpha()]
            shown = " ".join((line[max(0, a - 70):a] + "[[" + value + "]]" + line[b:b + 70]).split())
            marks.append((value, folded in terms or folded.removesuffix("s") in terms,
                          value.isupper() and all(not c.islower() for c in letters), shown))
    return len(text.split()), marks, signed


def cuad(pool) -> dict:
    parts = pool.map(_contract, legal.cuad_contracts(dev=True), chunksize=1)
    words = sum(n for n, _, _ in parts)
    marks = [m for _, found, _ in parts for m in found]
    signed = [sum(p[2][i] for p in parts) for i in (0, 1)]
    return {"contracts": len(parts), "words": words, "marks": len(marks),
            "per_1000": 1000 * len(marks) / words, "defined": sum(m[1] for m in marks),
            "capitals": sum(m[2] for m in marks), "signed": signed, "all": marks}


def existing(pool, part: str) -> dict:
    texts, gold = data.dev_gold(part)
    width = (lambda i: data.width_for(11, i)) if part.endswith("_wrapped") else (lambda i: None)
    return score(texts, gold, pool.map(_spans, [(t, width(i)) for i, t in enumerate(texts)], chunksize=16))


def held_templates(pool) -> dict:
    texts, gold = augment.legal_dev()
    return score(texts, gold, pool.map(_spans, [(t, None) for t in texts], chunksize=64))


def measure(path, parts=("tab", "cuad"), marks: int = 0, show=print) -> dict:
    """Prints one line per set and returns the results."""
    out = {}
    with multiprocessing.Pool(initializer=_load, initargs=(path,)) as pool:
        if "existing" in parts:
            for part in (*data.PARTS, *data.EXTRA_DEV):
                r = out[part] = existing(pool, part)
                show(f"{part}: F1 {r['f1']:.2%} precision {r['precision']:.2%} recall {r['recall']:.2%} "
                     f"found {r['found']} missed {r['missed']} wrong {r['false']} /1000 {r['false_per_1000']:.2f}")
        if "templates" in parts:
            r = out["legal_held"] = held_templates(pool)
            show(f"legal held templates: F1 {r['f1']:.2%} precision {r['precision']:.2%} "
                 f"recall {r['recall']:.2%} /1000 {r['false_per_1000']:.2f}")
        if "tab" in parts:
            r = out["tab"] = tab(pool)
            whole = " ".join(f"{k} {a}/{b} = {a / b:.1%}" for k, (a, b) in r["whole"].items())
            show(f"TAB dev ({r['documents']} judgments): names {r['names']} found {r['found']} "
                 f"missed {r['missed']} wrong {r['false']} precision {r['precision']:.1%} recall "
                 f"{r['recall']:.1%} F1 {r['f1']:.1%} chars hidden {r['coverage']:.1%} "
                 f"wrong/1000 {r['false_per_1000']:.2f} | hidden whole: {whole}")
        if "cuad" in parts:
            r = out["cuad"] = cuad(pool)
            show(f"CUAD dev ({r['contracts']} contracts, {r['words']} words): marks {r['marks']} "
                 f"per 1000 {r['per_1000']:.2f} defined terms {r['defined']} capitals in capital "
                 f"lines {r['capitals']} | names behind /s/ or Name: hidden {r['signed'][0]}/{r['signed'][1]}")
            for value, defined, capitals, line in random.Random(SEED).sample(r["all"], min(marks, r["marks"])):
                show(f"    {value!r}{' D' * defined}{' C' * capitals} | {line}")
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=names.MODEL_PATH)
    parser.add_argument("--marks", type=int, default=100)
    parser.add_argument("--existing", action="store_true")
    parser.add_argument("--held-templates", action="store_true")
    args = parser.parse_args()
    measure(args.model, (*["existing"] * args.existing, *["templates"] * args.held_templates, "tab", "cuad"),
            args.marks)
