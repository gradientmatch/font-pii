"""The font's reference against a second opinion on real contracts: counts only.

    PYTHONPATH=src:. .venv/bin/python -m bench.second_opinion read
    PYTHONPATH=src:. .venv/bin/python -m bench.second_opinion held-out --model some/model.json
    ... -m bench.second_opinion read --misses out.txt [--place block]   # the read part only: items

The second opinion is the NVIDIA GLiNER PII model's marks (score 0.5 or more) on contracts of CUAD,
made by bench/make/second_opinion.py:
`read` = 90 contracts of the training part (seed 1), which may be read item by item;
`held-out` = the 102 contracts of the development fifth, of which only these counts are read.
Its marks are trusted for names, addresses, ZIP codes and phone numbers only. A silver name that
the model more often calls a company in that contract is left out, as is one with a digit.
docs/NAMES.md, "A second opinion on real contracts", has the rules.
"""
import argparse
import collections
import json
import random
import re
import sys
from pathlib import Path

from bench import kinds, sets
from bench.detectors.ours import lines
from pii_font import names, oracle
from train import legal

HERE = sets.ROOT / "build" / "second-opinion"
MIN = 0.5
BLOCK = re.compile(r"/s/?|\bBy:|\bName:|\bTitle:|\bAttn|\bAttention|\bSignature|\bPrinted|\bWitness|\bPer:|\bIts:|-{6,}|_{6,}", re.I)


def documents(part: str) -> dict:
    if part == "held-out":
        return {f"cuaddev:{i}": text for i, (_, text) in enumerate(legal.cuad_contracts(dev=True))}
    contracts = legal.cuad_contracts(dev=False)
    return {f"cuad:{i}": text for i, (_, text) in enumerate(contracts)}


def font_spans(text: str, model):
    out = []
    for offset, line in lines(text):
        found = oracle.find_spans(line)
        out += [(offset + a, offset + b, kind) for a, b, kind in found]
        out += [(offset + a, offset + b, "name") for a, b in model.name_spans(line, [(a, b) for a, b, _ in found])]
    return sorted(out)


def merged(spans, text):
    """Silver spans of one group that overlap, or (names, addresses) are a few signs apart, as one."""
    by = collections.defaultdict(list)
    for a, b, label, score in spans:
        if score >= MIN:
            by[kinds.NEMOTRON[label]].append((a, b, label, score))
    out = []
    for group, items in by.items():
        cur = None
        for a, b, label, score in sorted(items):
            gap = text[cur[1]:a] if cur and a >= cur[1] else ""
            joins = group in ("name", "address") and re.fullmatch(r"[ .,\u00a0-]{1,3}", gap) and "\n" not in gap
            if cur and (a < cur[1] or joins):
                cur = [cur[0], max(b, cur[1])]
            else:
                if cur:
                    out.append((cur[0], cur[1], group))
                cur = [a, b]
        if cur:
            out.append((cur[0], cur[1], group))
    return sorted(out)


def cover(mask, text, a, b) -> str:
    at = [i for i in range(a, b) if not text[i].isspace()]
    hit = sum(mask[i] for i in at)
    return "none" if hit == 0 else "whole" if hit == len(at) else "part"


def context(text, mask, a, b, left=70, right=45) -> str:
    """The span in [[ ]], the font's marks in « », a line break as ⏎."""
    lo, hi = max(0, a - left), min(len(text), b + right)
    out = []
    for i in range(lo, hi):
        if i == a:
            out.append("[[")
        on = mask[i] and not text[i].isspace()
        before = i > lo and mask[i - 1] and not text[i - 1].isspace()
        if on and not before:
            out.append("«")
        if not on and before:
            out.append("»")
        if i == b:
            out.append("]]")
        out.append("⏎" if text[i] == "\n" else text[i])
    if hi == b:
        out.append("]]")
    return "".join(out)


def word(value: str) -> str:
    return re.sub(r"[^A-Za-z]", "", value).lower()


def rows_of(part: str, model, with_context: bool):
    docs = documents(part)
    rows, lone, words = [], [], 0
    for line in (HERE / part / "gl.jsonl").read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        if record["id"] not in docs:
            continue  # the judgments and test cases of the first run
        text = docs[record["id"]]
        words += len(text.split())
        marks = font_spans(text, model)
        mask = bytearray(len(text) + 1)
        for a, b, _ in marks:
            mask[a:b] = b"\x01" * (b - a)
        silver = bytearray(len(text) + 1)
        for a, b, _, _ in record["spans"]:
            silver[a:b] = b"\x01" * (b - a)
        for a, b, group in merged(record["spans"], text):
            left = text[max(0, a - 45):a].split("\n")[-1]
            right = text[b:b + 60].split("\n")[0]
            rows.append({"doc": record["id"], "group": group, "value": text[a:b], "cover": cover(mask, text, a, b),
                         "left": left, "right": right, "eol": not text[b:b + 60].split("\n")[0].strip(),
                         "context": context(text, mask, a, b) if with_context else ""})
        for a, b, kind in marks:
            if not any(silver[a:b]):
                lone.append({"doc": record["id"], "kind": kind,
                             "context": context(text, mask, a, b, 60, 40) if with_context else ""})
    return rows, lone, words, len(docs)


def place(r, org, person, full) -> str:
    parts = [word(w) for w in r["value"].split() if word(w)]
    if not parts or re.search(r"\d", r["value"]):
        return "noise"
    if all(org[r["doc"], w] > person[r["doc"], w] for w in parts):
        return "company"
    if BLOCK.search(r["left"]) or BLOCK.search(r["right"][:25]):
        return "block"
    if len(parts) == 1 and (r["doc"], parts[0]) in full:
        return "bare surname again"
    return "one word" if len(parts) == 1 else "running text"


def label_in_front(r) -> str:
    left = r["left"][-40:]
    for name, pattern in (("/s/", r"/ ?s ?/?\s*$"), ("Name:", r"Name\s*:\s*_*$"),
                          ("Attn", r"(?:Attn|Attention|ATTN)\.?\s*:?\s*(?:Mr\.?|Ms\.?|Dr\.?)?\s*$"), ("By:", r"By\s*:\s*$")):
        if re.search(pattern, left):
            return name
    return "no label in front"


def behind(r) -> str:
    if r["eol"]:
        return "end of line"
    if re.match(r"\s*[-_]{4,}", r["right"]):
        return "rule line"
    return "column gap" if re.match(r"\s{2,}", r["right"]) else "more text"


def form(r) -> str:
    v = r["value"].strip()
    if re.match(r"^[A-Z][A-Za-z'-]+ [A-Z] ?\.? ?[A-Z]", v):
        return "first, middle initial, surname"
    if re.match(r"^(?:[A-Z] ?\.? ?){1,3}[A-Z][A-Za-z'-]+$", v):
        return "initials and surname"
    return "one word" if len(v.split()) == 1 else "first and surname, other"


def measure(part: str, model_path=None, with_context=False) -> dict:
    model = names.Model.load(model_path) if model_path else names.Model.load()
    rows, lone, words, _ = rows_of(part, model, with_context)
    org = collections.Counter((r["doc"], w) for r in rows if r["group"] == "org" for w in map(word, r["value"].split()) if w)
    person = collections.Counter((r["doc"], w) for r in rows if r["group"] == "name" for w in map(word, r["value"].split()) if w)
    full = {(r["doc"], word(w)) for r in rows if r["group"] == "name" and len(r["value"].split()) > 1 for w in r["value"].split()}
    silver_names = [r for r in rows if r["group"] == "name"]
    for r in silver_names:
        r["place"] = place(r, org, person, full)
    people = [r for r in silver_names if r["place"] not in ("noise", "company")]
    tally = lambda items: dict(collections.Counter(r["cover"] for r in items))
    out = {"part": part, "documents": len({r["doc"] for r in rows}), "words": words}
    out["names"] = {"all": len(people), **tally(people)}
    out["names by place"] = {p: {"all": sum(r["place"] == p for r in people), **tally([r for r in people if r["place"] == p])}
                             for p in ("block", "running text", "bare surname again", "one word")}
    block = [r for r in people if r["place"] == "block"]
    for title, fn in (("block names by label in front", label_in_front), ("block names by what follows", behind),
                      ("block names by form", form)):
        out[title] = {k: {"all": sum(fn(r) == k for r in block), "whole": sum(fn(r) == k and r["cover"] == "whole" for r in block)}
                      for k in sorted({fn(r) for r in block})}
    out["contracts"] = {"with a person": len({r["doc"] for r in people}),
                        "with a name not hidden whole": len({r["doc"] for r in people if r["cover"] != "whole"}),
                        "with a name not hidden at all": len({r["doc"] for r in people if r["cover"] == "none"})}
    persons = collections.defaultdict(list)
    for r in people:
        persons[r["doc"], word(r["value"].split()[-1])].append(r["cover"])
    out["persons"] = {"all": len(persons), "readable somewhere": sum(any(c != "whole" for c in v) for v in persons.values()),
                      "never hidden whole": sum(all(c != "whole" for c in v) for v in persons.values())}
    zips = [r for r in rows if r["group"] == "postal" and re.fullmatch(r"\d{5}(?: ?- ?\d{4})?", r["value"].strip())]
    out["US-form ZIP"] = {"all": len(zips), **tally(zips)}
    for group in ("address", "phone", "email"):
        items = [r for r in rows if r["group"] == group]
        out[group] = {"all": len(items), **tally(items)}
    out["marks no silver span touches"] = dict(collections.Counter(r["kind"] for r in lone).most_common())
    out["such marks per 1,000 words"] = round(1000 * len(lone) / words, 3)
    out["_people"], out["_lone"] = people, lone
    return out


def show(result: dict) -> None:
    for key, value in result.items():
        if key.startswith("_"):
            continue
        if isinstance(value, dict) and all(isinstance(v, dict) for v in value.values()):
            print(f"{key}:")
            for k, v in sorted(value.items(), key=lambda kv: -kv[1].get("all", 0)):
                rest = ", ".join(f"{a} {b}" for a, b in v.items() if a != "all")
                print(f"    {k:32} {v.get('all', 0):5} | {rest}")
        else:
            print(f"{key}: {value}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("part", choices=("read", "held-out"))
    parser.add_argument("--model", help="a model file other than the one that ships")
    parser.add_argument("--json", help="write the counts here")
    parser.add_argument("--misses", help="read part only: write the names not hidden whole, and the marks no silver span touches")
    parser.add_argument("--place", help="with --misses: only names of this place (block, running text, ...)")
    args = parser.parse_args()
    if args.misses and args.part != "read":
        sys.exit("items of the held-out part are not to be read")
    result = measure(args.part, args.model, with_context=bool(args.misses))
    show(result)
    if args.json:
        Path(args.json).write_text(json.dumps({k: v for k, v in result.items() if not k.startswith("_")}, indent=1), encoding="utf-8")
    if args.misses:
        people = [r for r in result["_people"] if r["cover"] != "whole" and (not args.place or r["place"] == args.place)]
        random.Random(2).shuffle(people)
        with open(args.misses, "w", encoding="utf-8") as handle:
            for r in people:
                handle.write(f"{r['doc']:9} {r['place']:18} {r['cover']:5} | {r['context']}\n")
            handle.write("\n-- marks that no silver span touches --\n")
            for r in result["_lone"]:
                handle.write(f"{r['doc']:9} {r['kind']:8} | {r['context']}\n")
        print("wrote", args.misses)
