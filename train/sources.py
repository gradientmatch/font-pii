"""Training and development text from other open data sets, as (text, spans) like Nemotron.

    wnut        WNUT17 emerging entities (CC BY 4.0): short real posts
    gretel      Gretel synthetic documents (Apache 2.0)
    btc         Broad Twitter Corpus: real tweets (CC BY 4.0)
    multiconer  MultiCoNER v2 English: short sentences, all lower case (CC BY 4.0)

The test files are never opened here. To add a source, write a function that returns
rows and put it in TRAIN and, if it has a development split, in DEV.

    PYTHONPATH=src:. .venv/bin/python -m train.sources      # counts and samples
"""
import ast
import html
import random
import re

import pyarrow.parquet as pq

from train import data

# -- WNUT17 --------------------------------------------------------------------

_NO_SPACE_BEFORE = re.compile(r"^([.,!?;:%)\]}]+|…|'(s|m|re|ll|ve|d)|n't|’(s|m|re|ll|ve|d))$", re.I)
_NO_SPACE_AFTER = {"(", "[", "{", "$"}
_WNUT_LABEL = {"person": "first_name", "location": "city"}


def _join(tokens: list[tuple[str, str]]):
    """(token, tag) pairs back to text, with one span per entity."""
    text, spans, open_quote, glue = "", [], False, True
    for token, tag in tokens:
        token = html.unescape(token)
        closing = token == '"' and open_quote
        if not (glue or closing or _NO_SPACE_BEFORE.match(token)):
            text += " "
        start = len(text)
        text += token
        glue = token in _NO_SPACE_AFTER or (token == '"' and not open_quote)
        if token == '"':
            open_quote = not open_quote
        if tag == "O":
            continue
        kind = tag[2:]
        label = _WNUT_LABEL.get(kind, "company_name")
        if tag[0] == "I" and spans and spans[-1]["kind"] == kind:
            spans[-1]["end"] = len(text)
        else:
            spans.append({"start": start, "end": len(text), "label": label, "kind": kind})
    return text, _split_full(text, spans)


def _split_full(text: str, spans):
    """A person of several words is a first name and a last name, as in Nemotron."""
    out = []
    for s in spans:
        value = text[s["start"]:s["end"]]
        cut = value.find(" ")
        if s["label"] == "first_name" and cut > 0:
            out.append({"start": s["start"], "end": s["start"] + cut, "label": "first_name"})
            out.append({"start": s["start"] + cut + 1, "end": s["end"], "label": "last_name"})
        else:
            out.append({"start": s["start"], "end": s["end"], "label": s["label"]})
    return out


def wnut(file: str) -> list:
    raw = (data.DATA / "wnut17" / file).read_text(encoding="utf-8")
    rows = []
    for block in re.split(r"\n\s*\n", raw):
        tokens = [tuple(line.split("\t")[:2]) for line in block.splitlines() if "\t" in line.strip()]
        if tokens:
            rows.append(_join(tokens))
    return rows


# -- Gretel --------------------------------------------------------------------

_GRETEL_LABEL = {
    "first_name": "first_name", "last_name": "last_name", "name": "first_name",
    "company_name": "company_name", "city": "city", "state": "state", "country": "country",
    "street_address": "street_address", "address": "street_address",
}
_CAP = r"[A-Z][a-zà-ÿ]+"
_PAIR = re.compile(rf"\b({_CAP}) ({_CAP})\b")
_CUE = re.compile(rf"(?:\b(?:Dear|Mr|Mrs|Ms|Dr)\.? +|\b[Nn]ame\**:\**[ \t]*)({_CAP})")
_TITLE = re.compile(r"(?:(?:Mr|Mrs|Ms|Mx|Dr|Ind|Miss|Prof)\.? +)+")
_NOT_A_NAME = {"Sir", "Valued", "Customer", "Team", "All", "Madam", "Member", "Patient", "Client"}


def _occurrences(text: str, entities: list[dict]):
    spans, taken = [], set()
    found = []
    for e in entities:
        value, label = e["entity"].strip() if isinstance(e["entity"], str) else "", None
        title = _TITLE.match(value)
        if title and ("name" in e["types"] or "first_name" in e["types"]):
            value = value[title.end():]  # the title is not part of the name
        for kind in e["types"]:
            label = label or _GRETEL_LABEL.get(kind)
        if label and len(value) > 1:
            found.append((value, label))
    for value, label in sorted(set(found), key=lambda f: (-len(f[0]), f)):
        for m in re.finditer(rf"(?<![^\W\d_]){re.escape(value)}(?![^\W\d_])", text):
            if not taken.intersection(range(m.start(), m.end())):
                taken.update(range(m.start(), m.end()))
                spans.append({"start": m.start(), "end": m.end(), "label": label})
    # A full name is labelled whole; Nemotron has its two parts.
    out = []
    for s in sorted(spans, key=lambda s: s["start"]):
        value = text[s["start"]:s["end"]]
        cut = value.find(" ")
        if s["label"] == "first_name" and cut > 0:
            out.append({"start": s["start"], "end": s["start"] + cut, "label": "first_name"})
            out.append({"start": s["start"] + cut + 1, "end": s["end"], "label": "last_name"})
        else:
            out.append(s)
    return out, taken


def _unlabelled(text: str, taken: set, first: dict, last: dict) -> bool:
    """A name the entity list seems to have missed."""
    for m in _PAIR.finditer(text):
        a, b = m.group(1).lower(), m.group(2).lower()
        # Census percentages: common enough in both places to be a person.
        if first.get(a, 0) >= 0.01 and last.get(b, 0) >= 0.002 and not taken.intersection(range(m.start(), m.end())):
            return True
    for m in _CUE.finditer(text):
        word = m.group(1)
        if word not in _NOT_A_NAME and (word.lower() in first or word.lower() in last) and m.start(1) not in taken:
            return True
    return False


def gretel(split: str, clean: bool = True) -> list:
    if split not in ("train", "validation"):
        raise ValueError("the test split is not for this")
    table = pq.read_table(data.DATA / "gretel-pii-en" / f"{split}-00000-of-00001.parquet",
                          columns=["text", "entities"])
    first, last = data.census()
    rows = []
    for r in table.to_pylist():
        spans, taken = _occurrences(r["text"], ast.literal_eval(r["entities"]))
        if not (clean and _unlabelled(r["text"], taken, first, last)):
            rows.append((r["text"], spans))
    return rows


# -- Broad Twitter Corpus ------------------------------------------------------

_BTC_KIND = {"PER": "person", "LOC": "location", "ORG": "corporation"}
BTC_TRAIN = ("a", "b", "e", "g")  # h is the development set; f, in test/, is never opened


def _conll(path, pick) -> list:
    """Blocks of a CoNLL file as (token, tag) lists. pick: fields of a line -> pair or None."""
    rows = []
    for block in re.split(r"\n\s*\n", path.read_text(encoding="utf-8")):
        tokens = [pair for pair in (pick(line) for line in block.splitlines()) if pair]
        if tokens:
            rows.append(_join(tokens))
    return rows


def _btc_line(line: str):
    fields = line.split("\t")
    if len(fields) < 2 or not fields[0]:
        return None
    tag = fields[-1].strip()
    if tag != "O":
        tag = tag[:2] + _BTC_KIND[tag[2:]]
    return fields[0], tag


def _no_handles(row):
    """The corpus labels many "@" signs and account handles as persons; a handle is not a name here."""
    text, spans = row
    return text, [s for s in spans
                  if not (text[s["start"]] == "@" or text[:s["start"]].rstrip().endswith("@"))]


def btc(files=BTC_TRAIN) -> list:
    folder = data.DATA / "broad-twitter-corpus"
    return [_no_handles(row) for f in files
            for row in _conll(folder / ("dev" if f == "h" else "train") / f"{f}.conll", _btc_line)]


# -- MultiCoNER ----------------------------------------------------------------

_PERSON_TYPES = {"Artist", "Athlete", "Politician", "OtherPER", "Scientist", "SportsManager", "Cleric"}
_COMPANY_TYPES = {"ORG", "PublicCorp", "PrivateCorp", "CarManufacturer", "AerospaceManufacturer"}


def _multiconer_line(line: str):
    fields = line.split()
    if len(fields) != 4 or line.startswith("# id"):
        return None
    tag = fields[3]
    if tag != "O":
        kind = tag[2:]
        if kind in _PERSON_TYPES:
            tag = tag[:2] + "person"
        elif kind == "HumanSettlement":
            tag = tag[:2] + "location"
        elif kind in _COMPANY_TYPES:
            tag = tag[:2] + "corporation"
        else:
            tag = "O"
    return fields[0], tag


def multiconer(split: str) -> list:
    if split not in ("train", "dev"):
        raise ValueError("the test split is not for this")
    return _conll(data.DATA / "multiconer-v2-en" / f"en_{split}.conll", _multiconer_line)


# -- what is used --------------------------------------------------------------

def gretel_train(count: int = 50_000) -> list:
    rows = gretel("train")
    random.Random(5).shuffle(rows)
    return rows[:count]


TRAIN = {"wnut": lambda: wnut("wnut17train.conll"), "gretel": gretel_train}
DEV = {"wnut_dev": lambda: wnut("emerging.dev.conll"), "gretel_val": lambda: gretel("validation")}
if not data.ROUND3:  # added in round 4
    TRAIN.update({"btc": btc, "multiconer": lambda: multiconer("train")})
    DEV.update({"btc_dev": lambda: btc(("h",)), "multiconer_dev": lambda: multiconer("dev")})


if __name__ == "__main__":
    for name, rows in (("wnut train", TRAIN["wnut"]()), ("wnut dev", DEV["wnut_dev"]())):
        named = [r for r in rows if any(s["label"] == "first_name" for s in r[1])]
        print(name, len(rows), "with a person", len(named))
        for text, spans in named[:5]:
            print("   ", text, [text[s["start"]:s["end"]] for s in spans])
    for split in ("train", "validation"):
        every, kept = gretel(split, False), gretel(split)
        print("gretel", split, len(every), "kept", len(kept))
    texts = {t for t, _ in gretel("validation")}
    dropped = [r for r in gretel("validation", False) if r[0] not in texts]
    for text, spans in dropped[:6]:
        print("DROPPED", text[:300].replace("\n", " | "), [text[s["start"]:s["end"]] for s in spans])
    for text, spans in [r for r in gretel("validation") if not any(s["label"].endswith("_name") for s in r[1])][:8]:
        print("NO NAME", text[:300].replace("\n", " | "))
