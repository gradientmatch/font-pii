"""Contract lines that know their document (docs/NAMES.md, "Legal and business text").

The second opinion's marks on the training contracts (build/second-opinion/rest/gl.jsonl, made by
bench/make/second_opinion.py) say who the persons of a contract are. Their surnames are carried
through the contract, so that "Hargrove shall deliver" is a line with a name, and a line that holds
such a surname is no longer taken to hold no person. The 90 contracts of the second opinion's `read`
part are the development measure: no line of them is read here.

    PYTHONPATH=src:. .venv/bin/python -m train.contracts             # counts
    PYTHONPATH=src:. .venv/bin/python -m train.contracts --sample 300 --out file.txt
"""
import argparse
import collections
import hashlib
import json
import multiprocessing
import random
import re
from pathlib import Path

import numpy as np

from pii_font import names
from train import augment, data, legal, wordlist

MARKS = data.ROOT / "build" / "second-opinion" / "rest" / "gl.jsonl"
READ, READ_SEED = 90, 1  # the draw of bench/make/second_opinion.py
MIN_SCORE = 0.5
_GROUP = {"first_name": "name", "last_name": "name", "company_name": "org"}
_JOINS = re.compile(r"[ .,\u00a0-]{1,3}")
_SUFFIX = re.compile(r"(?:,?\s+(?:Jr|Sr|II|III|IV|M\.?D|Ph\.?D|Esq|CPA|MBA)\.?)+$", re.I)
_POSSESSIVE = re.compile(r"['\u2019][sS](?![A-Za-z])")
_RUN = re.compile(r"[A-Za-z]+")
# A mark with one of these words is a company, whatever the marks call it.
_COMPANY_WORD = re.compile(r"(?<![A-Za-z])(?:Inc|Incorporated|LLC|Ltd|Limited|Corp|Corporation|Company|Co|LLP|PLC|GmbH)"
                           r"(?![A-Za-z])", re.I)
# A word in front of one of these is part of a company's name, not a person said again.
_COMPANY_BEHIND = re.compile(
    r"[ \t\u00a0]*,?[ \t\u00a0]*(?:&|(?:Inc|Incorporated|LLC|L\.L\.C|Ltd|Limited|Corp|Corporation|Company|Co|L\.P|LP|"
    r"LLP|PLC|N\.V|S\.A|AG|GmbH|Communications|Enterprises|Holdings|Group|Industries|Technologies|"
    r"Partners|Systems|Solutions|International|Associates|Ventures|Capital|Labs|Laboratories|"
    r"Pharmaceuticals|Entertainment|Media|Networks|Services|Bank|Trust|Fund)(?![A-Za-z]))", re.I)


def training_contracts() -> list[tuple[int, str]]:
    """(index among CUAD's training contracts, text), without the 90 of the `read` part."""
    contracts = legal.cuad_contracts(dev=False)
    order = list(range(len(contracts)))
    random.Random(READ_SEED).shuffle(order)
    read = set(order[:READ])
    return [(i, text) for i, (_, text) in enumerate(contracts) if i not in read]


def read_marks() -> dict[int, list]:
    out = {}
    for line in MARKS.read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        out[int(record["id"].removeprefix("cuad:"))] = record["spans"]
    return out


def _merged(spans, text) -> list[tuple[int, int, str]]:
    """Person and company marks; marks of one group that overlap, or are a few signs apart, as one
    (as bench/second_opinion.py counts them)."""
    by = collections.defaultdict(list)
    for a, b, label, score in spans:
        if score >= MIN_SCORE and label in _GROUP:
            by[_GROUP[label]].append((a, b))
    out = []
    for group, items in by.items():
        current = None
        for a, b in sorted(items):
            gap = text[current[1]:a] if current and a >= current[1] else ""
            if current and (a < current[1] or (_JOINS.fullmatch(gap) and "\n" not in gap)):
                current = [current[0], max(b, current[1])]
            else:
                if current:
                    out.append((current[0], current[1], group))
                current = [a, b]
        if current:
            out.append((current[0], current[1], group))
    return sorted(out)


def _words(value: str) -> list[str]:
    """The runs of letters in lower case, without a possessive: "MIL/JOHN'S" gives mil, john."""
    return [w.lower() for w in _RUN.findall(_POSSESSIVE.sub("", value))]


def _surname(value: str) -> str:
    """The surname of a marked name of two or more words, or "": the last word, the first of
    "Surname, Given"."""
    value = _SUFFIX.sub("", value).strip()
    if "," in value:
        value = value.split(",")[0]
        words = value.split()
    else:
        words = value.split()
        if len(words) < 2:
            return ""
    return words[-1].strip(".,;:'\"()[]_-") if words else ""


def persons(text: str, spans, ordinary: set) -> tuple[list[tuple[int, int]], set[str], list[tuple[int, int]]]:
    """The marked names of one contract, the surnames to carry through it and the company marks."""
    marks = _merged(spans, text)
    org = collections.Counter(w for a, b, g in marks if g == "org" for w in _words(text[a:b]))
    person = collections.Counter(w for a, b, g in marks if g == "name" for w in _words(text[a:b]))
    found, surnames, part_of_full = [], set(), set()
    for a, b, group in marks:
        if group != "name":
            continue
        title = legal._HONORIFIC.match(text[a:b])
        if title:
            a += title.end()
        value = re.sub(r"['\u2019][sS]$", "", text[a:b].rstrip(" _-"))
        b = a + len(value)
        words = _words(value)
        if (not words or not value[0].isupper() or re.search(r"\d", value) or _COMPANY_WORD.search(value)
                or all(org[w] > person[w] for w in words)):
            continue
        found.append((a, b, words))
        if len(value.split()) > 1:
            part_of_full.update(words)
            last = _surname(value)
            keys = _words(last)
            if (keys and len(keys[-1]) >= 3 and last[0].isupper() and all(org[k] <= person[k] for k in keys)
                    and legal.names.fold(last) not in ordinary):
                surnames.add(last)
    # A mark of one word counts only as a word of a full marked name of this contract.
    marked = [(a, b) for a, b, words in found if len(text[a:b].split()) > 1
              or (len(words[-1]) >= 2 and words[-1] in part_of_full and words[-1] not in ordinary
                  and org[words[-1]] <= person[words[-1]])]
    return marked, surnames, [(a, b) for a, b, g in marks if g == "org"]


def carried(text: str, surnames: set[str], companies=()) -> list[tuple[int, int]]:
    """Every occurrence of a surname with a capital or in capitals, unless a company form stands
    right behind it or the marks call that place a company."""
    inside = bytearray(len(text) + 1)
    for a, b in companies:
        inside[a:b] = b"\x01" * (b - a)
    out = []
    for surname in surnames:
        pattern = rf"(?<![^\W\d_]){re.escape(surname)}(?![^\W\d_])"
        for match in re.finditer(pattern, text, re.I):
            if (match.group()[0].isupper() and not any(inside[match.start():match.end()])
                    and not _COMPANY_BEHIND.match(text, match.end())):
                out.append(match.span())
    return sorted(out)


def _union(spans) -> list[tuple[int, int]]:
    out = []
    for a, b in sorted(spans):
        if out and a <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def contracts(count: int, seed: int = 3):
    """(lines without a person, lines with one, the surnames): `count` of the first, all of the
    second; a line with a person comes with the (start, end) of its names. The lines are wrapped
    as those of legal.cuad_lines."""
    texts = training_contracts()
    marks = read_marks()
    missing = [i for i, _ in texts if i not in marks]
    assert not missing, f"{MARKS} lacks {len(missing)} contracts"
    ordinary = legal.ordinary_words([(None, text) for _, text in texts])
    holds_none = legal.NoPerson([(None, text) for _, text in texts])
    rng = random.Random(seed)
    plain, people, surnames, seen = [], [], {}, set()
    for index, text in texts:
        marked, last, companies = persons(text, marks[index], ordinary)
        surnames[index] = last
        found = _union(marked + carried(text, last, companies))
        keys = {legal.names.fold(s) for s in last}
        terms = legal.defined_terms(text)
        for start, line in data.lines(text):
            width = rng.randint(30, 100) if rng.random() < 0.5 else None
            for offset, piece in data.wrap(line, width) if width else [(0, line)]:
                offset += start + len(piece) - len(piece.lstrip())
                piece = piece.strip()
                if not legal._WORD.findall(piece) or piece in seen:
                    continue
                end = offset + len(piece)
                inside = []
                for a, b in found:
                    a, b = max(a, offset) - offset, min(b, end) - offset
                    while a < b and piece[a] in " .,":
                        a += 1
                    while a < b and piece[b - 1] in " ,":
                        b -= 1
                    if a < b:
                        inside.append((a, b))
                if inside:
                    seen.add(piece)
                    people.append((piece, inside))
                elif (not any(w[0].isupper() and legal.names.fold(w) in keys for w in legal._WORD.findall(piece))
                        and holds_none(piece, terms)):
                    seen.add(piece)
                    plain.append(piece)
    rng.shuffle(plain)
    rng.shuffle(people)
    return plain[:count], people, surnames


# -- arrays for the learner -----------------------------------------------------

LINES, LINES_SEED = 40_000, 3  # lines without a person in the cache
COPIES = 4  # copies of the lines with a person, with drawn names, in the cache


def cache() -> dict:
    """Arrays with a vocabulary of their own: "plain" (lines without a person), "people" (lines with
    one, as they are) and "swapped" (COPIES copies of those with drawn names in place of each
    person's). The file is named after the code and the marks, so a change there makes new lines."""
    def build():
        plain, people, _ = contracts(LINES, LINES_SEED)
        rows = [(line, legal._labels(line, spans), None) for line, spans in people]
        pool, rng = augment.Pool(), random.Random(augment.LEGAL_SEED + 4)
        swapped = []
        for _ in range(COPIES):
            swapped += [(*augment.replace_names(line, spans, pool, rng), None) for line, spans, _ in rows]
        sets = {"plain": [(line, [], None) for line in plain], "people": rows, "swapped": swapped}
        words: dict[str, int] = {}
        with multiprocessing.Pool() as workers:
            out = {name: augment._collect(words, jobs, workers) for name, jobs in sets.items()}
        out["vocab"] = list(words)
        return out

    digest = hashlib.sha256()
    for path in (__file__, legal.__file__, MARKS):
        digest.update(Path(path).read_bytes())
    return augment._kept(f"contracts-{digest.hexdigest()[:8]}.pkl", build)


# Document numbers of the three sets; augment.add_legal's own contract lines are numbered from
# OLD_LINES on.
OLD_LINES = 120 * 1_000_000
_FIRST_DOC = {"plain": 121, "people": 122, "swapped": 123}


def add(corpus: dict, plain: int = 0, people: int = 0, swapped: int = 0, counted: int = 1,
        unlearned: bool = False) -> dict:
    """The corpus with the contract lines: `plain` lines without a person, `people` copies of the
    lines with one as they are (0 or more, the same lines again) and `swapped` copies with drawn
    names. counted: the word list and the classes count the lines without a person, never the
    others. unlearned: the old contract lines that augment.add_legal put in stay for the word list
    and classes, but no rule learns from them, and the new ones do not count (to add rules to a
    model and keep its word list)."""
    from train.limits import keep  # train.limits imports train.learn, which imports this module

    extra = cache()
    words = {w: i for i, w in enumerate(corpus["vocab"])}
    remap = np.array([words.setdefault(w, len(words)) for w in extra["vocab"]], np.int32)

    def part(name, arrays, number):
        word = arrays["word"]
        return dict(arrays, word=np.where(word >= 0, remap[np.maximum(word, 0)], word).astype(np.int32),
                    doc=arrays["doc"] + (_FIRST_DOC[name] + 10 * number) * 1_000_000)

    wanted = []  # (arrays, counted)
    if plain:
        assert plain <= LINES
        wanted.append((part("plain", keep(extra["plain"], extra["plain"]["doc"] < plain), 0),
                       counted >= 1 and not unlearned))
    wanted += [(part("people", extra["people"], i), False) for i in range(people)]
    if swapped:
        assert swapped <= COPIES
        a = extra["swapped"]
        rows = int(a["doc"].max() + 1) * swapped // COPIES
        wanted.append((part("swapped", keep(a, a["doc"] < rows), 0), False))
    out = dict(corpus, vocab=list(words))
    for arrays, count in wanted:
        key = "sources" if count else "extra"
        out[key] = arrays if out.get(key) is None else wordlist.joined(out[key], arrays)
    if unlearned:
        out["unlearned"] = (OLD_LINES, OLD_LINES + 1_000_000)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample", type=int, default=0, help="lines of each kind, drawn at random")
    parser.add_argument("--out", help="where the sample goes; it holds contract text")
    args = parser.parse_args()
    plain, people, surnames = contracts(30_000)
    print("contracts", len(surnames), "with a surname", sum(bool(s) for s in surnames.values()))
    print("carried surnames", sum(map(len, surnames.values())),
          "distinct", len({w.lower() for s in surnames.values() for w in s}))
    print("lines without a person", len(plain), "lines with one", len(people),
          "names in them", sum(len(s) for _, s in people))
    if args.sample:
        rng = random.Random(4)
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write("-- surnames --\n")
            for index, found in surnames.items():
                if found:
                    handle.write(f"cuad:{index}: {', '.join(sorted(found))}\n")
            handle.write("-- lines with a person --\n")
            for line, spans in rng.sample(people, min(args.sample, len(people))):
                out, at = "", 0
                for a, b in spans:
                    out += line[at:a] + "«" + line[a:b] + "»"
                    at = b
                handle.write(out + line[at:] + "\n")
            handle.write("-- lines without a person --\n")
            for line in rng.sample(plain, min(args.sample, len(plain))):
                handle.write(line + "\n")
        print("wrote", args.out)
