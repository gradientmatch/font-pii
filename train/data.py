"""Loads the data and turns documents into token arrays.

    PYTHONPATH=src:. .venv/bin/python -m train.data        # builds the caches in build/names/

The test file is read only by train.evaluate (final scoring).
"""
import ast
import csv
import multiprocessing
import os
import pickle
import random
import re
from array import array
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

from pii_font import names

# NAMES_ORACLE=round3 repeats the training of the round 3 model exactly: its oracle, and none of the
# data, lists or settings added since.
ROUND3 = os.environ.get("NAMES_ORACLE") == "round3"
if ROUND3:
    from train.oracle_round3 import find_spans
else:
    from pii_font.oracle import find_spans
from train.scoring import merge_gold

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
WORK = Path(os.environ.get("NAMES_WORK", ROOT / "build" / "names"))
# Rows of the training file that are never trained on. The file holds 50,000 US documents and then
# 50,000 international ones, so "dev" (the last 5,000 rows, as in docs/NAMES.md) is all
# international while the report set (first test rows) is all US. "dev_us" covers that.
DEV_SETS = {"dev": (95_000, 100_000), "dev_us": (45_000, 50_000)}
PARTS = ("dev", "dev_wrapped", "dev_us", "dev_us_wrapped")
FOLDS = 10
WRAP_SHARE = 0.3  # share of training documents that are added a second time, wrapped

# Label of a token.
O, FIRST, LAST, COMPANY, PLACE, LABELLED = range(6)
_LABEL = {"first_name": FIRST, "last_name": LAST, "company_name": COMPANY}
_LABEL.update(dict.fromkeys(("city", "state", "country", "county", "street_address"), PLACE))


def load(split: str, rows: slice | None = None) -> list[tuple[str, list[dict]]]:
    table = pq.read_table(
        DATA / "nemotron-pii" / f"{split}-00000-of-00001.parquet", columns=["text", "spans"]
    )
    if rows is not None:
        table = table.slice(rows.start or 0, rows.stop - (rows.start or 0))
    out = []
    for r in table.to_pylist():
        spans = r["spans"]
        out.append((r["text"], ast.literal_eval(spans) if isinstance(spans, str) else spans))
    return out


def train_rows(limit: int | None = None):
    rows = load("train")
    held = [range(*r) for r in DEV_SETS.values()]
    rows = [r for i, r in enumerate(rows) if not any(i in h for h in held)]
    return rows[:limit]


def dev_rows(name: str = "dev"):
    return load("train", slice(*DEV_SETS[name]))


# -- lines -------------------------------------------------------------------

def wrap(line: str, width: int) -> list[tuple[int, str]]:
    """Greedy wrap as a browser does it: at a space, or after a hyphen. Long words overflow."""
    pieces, start, n = [], 0, len(line)
    while n - start > width:
        cut = None
        for i in range(start + width, start, -1):
            if line[i] == " ":
                cut = (i, i + 1)
                break
            if line[i - 1] == "-" and i - 1 > start:
                cut = (i, i)
                break
        if cut is None:
            for i in range(start + width + 1, n):
                if line[i] == " ":
                    cut = (i, i + 1)
                    break
        if cut is None:
            break
        pieces.append((start, line[start:cut[0]]))
        start = cut[1]
    pieces.append((start, line[start:]))
    return pieces


def lines(text: str, width: int | None = None):
    """(offset, line) for every line of a document, as the font would see it."""
    offset = 0
    for part in re.split("(\r\n|\r|\n)", text):
        if part and part[0] not in "\r\n":
            for start, piece in wrap(part, width) if width else [(0, part)]:
                if piece:
                    yield offset + start, piece
        offset += len(part)


def width_for(seed: int, index: int) -> int:
    return random.Random(seed * 1_000_003 + index).randint(30, 100)


def taken_spans(line: str) -> list[tuple[int, int]]:
    return [(a, b) for a, b, _ in find_spans(line)]


# -- token arrays --------------------------------------------------------------

def _tokens_of(job):
    """One document -> (words, tokens). A token is (word index or -K-1, shape, label, start, end)."""
    text, spans, width = job
    labels = {}
    for s in spans:
        code = _LABEL.get(s["label"], LABELLED)
        for i in range(s["start"], s["end"]):
            labels[i] = code
    segments = []
    for offset, line in lines(text, width):
        for tokens in names.tokenize(line, taken_spans(line)):
            segment = []
            for start, end, kind in tokens:
                word = line[start:end] if kind < 0 else None
                segment.append((
                    names.fold(word) if word else kind,
                    names.shape_of(word) if word else names.NOT_A_WORD,
                    labels.get(offset + start, O),
                    offset + start,
                    offset + end,
                ))
            segments.append(segment)
    return segments


class Corpus:
    """Flat arrays over all tokens of many documents."""

    def __init__(self, vocab: dict):
        self.vocab = vocab  # folded word -> id
        self.word = array("i")  # word id, or -K-1 for a non-word
        self.shape = array("b")
        self.label = array("b")
        self.doc = array("i")
        self.start = array("i")
        self.end = array("i")
        self.seg = array("i", [0])  # first token of every segment

    def add(self, doc: int, segments):
        for segment in segments:
            for what, shape, label, start, end in segment:
                if isinstance(what, str):
                    number = self.vocab.get(what)
                    if number is None:
                        number = self.vocab[what] = len(self.vocab)
                else:
                    number = -what - 1
                self.word.append(number)
                self.shape.append(shape)
                self.label.append(label)
                self.doc.append(doc)
                self.start.append(start)
                self.end.append(end)
            self.seg.append(len(self.word))

    def arrays(self):
        return {
            "word": np.frombuffer(self.word, np.int32),
            "shape": np.frombuffer(self.shape, np.int8),
            "label": np.frombuffer(self.label, np.int8),
            "doc": np.frombuffer(self.doc, np.int32),
            "start": np.frombuffer(self.start, np.int32),
            "end": np.frombuffer(self.end, np.int32),
            "seg": np.frombuffer(self.seg, np.int32),
        }


def build_corpus(rows, vocab, wrap_share=0.0, wrap_all=False, seed=7, pool=None):
    """Arrays for the documents. wrap_share adds wrapped copies; wrap_all wraps every document."""
    rng = random.Random(seed)
    jobs, ids = [], []
    for i, (text, spans) in enumerate(rows):
        jobs.append((text, spans, width_for(seed, i) if wrap_all else None))
        ids.append(i)
        if wrap_share and rng.random() < wrap_share:
            jobs.append((text, spans, width_for(seed, i)))
            ids.append(i)
    corpus = Corpus(vocab)
    mapper = pool.imap(_tokens_of, jobs, chunksize=64) if pool else map(_tokens_of, jobs)
    for doc, segments in zip(ids, mapper):
        corpus.add(doc, segments)
    return corpus.arrays()


def cache(limit: int | None = None) -> dict:
    """Training and development arrays, built once per size."""
    path = WORK / f"corpus2-{limit or 'all'}.pkl"  # 2: * _ ` are not tokens
    if path.exists():
        with open(path, "rb") as handle:
            return pickle.load(handle)
    WORK.mkdir(parents=True, exist_ok=True)
    rows = train_rows(limit)
    vocab: dict[str, int] = {}
    with multiprocessing.Pool() as pool:
        out = {"train": build_corpus(rows, vocab, wrap_share=WRAP_SHARE, pool=pool)}
        out["train_vocab"] = len(vocab)
        for part in PARTS:
            wrapped = part.endswith("_wrapped")
            out[part] = build_corpus(
                dev_rows(part.removesuffix("_wrapped")), vocab, wrap_all=wrapped, seed=11, pool=pool
            )
    out["vocab"] = list(vocab)
    out["rows"] = len(rows)
    with open(path, "wb") as handle:
        pickle.dump(out, handle, protocol=5)
    return out


def dev_gold(part: str = "dev"):
    """Texts and expected names of a development set. Wrapped: names are cut at line breaks."""
    if part in EXTRA_DEV:
        return extra_dev(part)[1:]
    rows = dev_rows(part.removesuffix("_wrapped"))
    texts = [t for t, _ in rows]
    gold = [merge_gold(t, s) for t, s in rows]
    if part.endswith("_wrapped"):
        gold = [cut_at_breaks(t, g, width_for(11, i)) for i, (t, g) in enumerate(zip(texts, gold))]
    return texts, gold


def cut_at_breaks(text: str, spans, width: int):
    """The part of each expected name that is on each visual line."""
    out = []
    for offset, line in lines(text, width):
        for start, end in spans:
            a, b = max(start, offset), min(end, offset + len(line))
            while a < b and text[a] == " ":
                a += 1
            while a < b and text[b - 1] == " ":
                b -= 1
            if a < b:
                out.append((a, b))
    return out


# -- the other development sets -------------------------------------------------

# Chosen on the mean F1 of CASUAL_DEV and dev_us. The others are watched, not part of the mean.
CASUAL_DEV = ("casual_hand", "casual_held", "wnut_dev", "gretel_val")
EXTRA_DEV = (*CASUAL_DEV, "canadian_feed")
if not ROUND3:
    CASUAL_DEV = (*CASUAL_DEV, "btc_dev")
    # lower_neg: lower-cased lines without names, for false alarms only.
    EXTRA_DEV = (*CASUAL_DEV, "canadian_feed", "multiconer_dev", "lower_neg")


def extra_dev(part: str):
    """(rows, texts, expected names) of one of EXTRA_DEV. Rows are (text, spans)."""
    from train import augment, canadian_test, everyday_test, sources

    if part == "lower_neg":
        texts = augment.lower_negatives()
        return [(t, []) for t in texts], texts, [[] for _ in texts]
    if part in sources.DEV:
        rows = sources.DEV[part]()
        return rows, [t for t, _ in rows], [merge_gold(t, s) for t, s in rows]
    if part == "casual_held":
        texts, gold = augment.casual_dev()
    elif part == "casual_hand":
        texts, gold = everyday_test.generate()[:2]
    else:
        texts, gold = canadian_test.generate("feed")[:2]
    rows = [(t, [{"start": a, "end": b, "label": "first_name"} for a, b in g]) for t, g in zip(texts, gold)]
    return rows, texts, gold


# -- name lists ----------------------------------------------------------------

_WORD = re.compile("[" + "".join(sorted(names.LETTERS)) + "]+")


def census():
    """{word: percent} for first names and for last names."""
    first: dict[str, float] = {}
    last: dict[str, float] = {}
    for name, target in (("male.first", first), ("female.first", first), ("all.last", last)):
        for line in open(DATA / "census-1990" / f"dist.{name}", encoding="ascii"):
            word, percent = line.split()[:2]
            target[word.lower()] = max(target.get(word.lower(), 0.0), float(percent))
    return first, last


def quebec() -> dict[str, int]:
    """{word: births 1980-2025} from first names, compound names split into words."""
    counts: dict[str, int] = {}
    for name in ("filles", "garcons"):
        with open(DATA / "quebec-first-names" / f"{name}.csv", encoding="utf-8-sig") as handle:
            for row in csv.reader(handle):
                if row[0] == "PRENOMS":
                    continue
                total = sum(int(x) for x in row[1:] if x.isdigit())
                for word in _WORD.findall(row[0]):
                    if len(word) > 1 and total:
                        counts[names.fold(word)] = counts.get(names.fold(word), 0) + total
    return counts


def ontario() -> dict[str, int]:
    """{word: births} from Ontario first names. Births since 2000 count four times: the lists
    reach back to 1913 and the names wanted are those of people alive today."""
    counts: dict[str, int] = {}
    for name in ("female", "male"):
        with open(DATA / "ontario-first-names" / f"{name}.csv", encoding="utf-8-sig") as handle:
            for row in csv.reader(handle):
                if not row[0].isdigit():
                    continue
                weight = int(row[2]) * (4 if int(row[0]) >= 2000 else 1)
                for word in _WORD.findall(row[1]):
                    if len(word) > 1:
                        counts[names.fold(word)] = counts.get(names.fold(word), 0) + weight
    return counts


def ssa(since: int = 1940) -> dict[str, int]:
    """{word: births} from US Social Security first names, for people likely to be alive."""
    counts: dict[str, int] = {}
    for year in range(since, 2100):
        path = DATA / "ssa-first-names" / f"yob{year}.txt"
        if not path.exists():
            break
        with open(path, encoding="ascii") as handle:
            for line in handle:
                name, _, count = line.strip().split(",")[0], None, line.strip().split(",")[2]
                word = names.fold(name)
                counts[word] = counts.get(word, 0) + int(count)
    return counts


def census2010() -> dict[str, int]:
    """{word: people} from the US Census 2010 surnames. The race columns are not read."""
    counts: dict[str, int] = {}
    with open(DATA / "census-2010-surnames" / "Names_2010Census.csv", encoding="ascii") as handle:
        for row in csv.DictReader(handle):
            if row["name"] != "ALL OTHER NAMES":
                word = names.fold(row["name"])
                counts[word] = counts.get(word, 0) + int(row["count"])
    return counts


def statcan() -> dict[str, int]:
    """{word: births since 1991} from Statistics Canada first names."""
    counts: dict[str, int] = {}
    with open(DATA / "statcan-first-names" / "first-names.csv", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            if row["count"].isdigit():
                for word in _WORD.findall(row["name"]):
                    if len(word) > 1:
                        counts[names.fold(word)] = counts.get(names.fold(word), 0) + int(row["count"])
    return counts


# -- places -------------------------------------------------------------------

def canadian_places(people: int = 0) -> list[tuple[str, int]]:
    """(name, population) of populated places and parks and lakes from GeoNames, largest first."""
    out: dict[str, int] = {}
    with open(DATA / "geonames-ca" / "CA.txt", encoding="utf-8") as handle:
        for line in handle:
            row = line.split("\t")
            if row[6] == "P" and row[14].isdigit() and int(row[14]) >= people:
                out[row[1]] = max(out.get(row[1], 0), int(row[14]))
    return sorted(out.items(), key=lambda item: (-item[1], item[0]))


def us_places() -> list[str]:
    """Names of US places from the Census gazetteer, without their kind ("city", "CDP")."""
    out = set()
    with open(DATA / "census-gazetteer-places" / "2024_Gaz_place_national.txt", encoding="utf-8") as handle:
        next(handle)
        for line in handle:
            name = re.sub(r"( (city|town|village|borough|CDP|municipality|city and borough|urban county|comunidad|zona urbana))"
                          r"( \(balance\))?$", "", line.split("\t")[3])
            if not re.search(r"[(/]| government| County$", name):
                out.add(name)
    return sorted(out)


# More name lists go here:
# a function returning {folded word: count}. FIRST_LISTS feed Lists.first, LAST_LISTS
# Lists.last; `per` is the count that stands for one census percent.
FIRST_LISTS = [(ssa, 1_500_000), (quebec, 6000), (ontario, 30_000)]
LAST_LISTS = [(census2010, 2_950_000)]


if __name__ == "__main__":
    import sys

    result = cache(int(sys.argv[1]) if len(sys.argv) > 1 else None)
    print("rows", result["rows"], "vocabulary", len(result["vocab"]),
          "train tokens", len(result["train"]["word"]), "dev tokens", len(result["dev"]["word"]))
