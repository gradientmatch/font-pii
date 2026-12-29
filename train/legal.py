"""Legal and business text: judgments from TAB and contracts from CUAD.

    tab    Text Anonymization Benchmark, training part (MIT, Norsk Regnesentral): judgments of the
           European Court of Human Rights with labelled persons
    cuad   CUAD v1 (CC BY 4.0, The Atticus Project): US commercial contracts, no labels for people

In both, one fifth is a development part that is never trained on (docs/NAMES.md): TAB documents
whose doc_id, read as a number, divides by five; contracts whose index in the file gives 4 when
divided by five. No other file of either set is read. The files are only parsed.

    PYTHONPATH=src:. .venv/bin/python -m train.legal      # counts, rules for CUAD lines, samples
"""
import json
import random
import re
import zipfile

from pii_font import names
from train import data

FIFTH = 5

_HONORIFIC = re.compile(r"^(?:(?:Mr|Mrs|Ms|Miss|Dr|Prof|Sir|Judge|Justice)(?![^\W\d_])\.?\s*)+")
_INITIALS = re.compile(r"(?:[^\W\d_]\.[ \u00a0-]*)+(?:[^\W\d_]\.?)?|[^\W\d_]\.?")


def tab_documents(dev: bool) -> list[dict]:
    """One row per doc_id (that of the first annotator), of the development or the training part."""
    with zipfile.ZipFile(data.DATA / "tab-train" / "echr_train.zip") as archive:
        rows = json.loads(archive.read("echr_train.json"))
    first: dict[str, dict] = {}
    for row in sorted(rows, key=lambda r: (r["doc_id"], str(r["annotator_id"]))):
        first.setdefault(row["doc_id"], row)
    return [row for key, row in first.items() if (int(re.sub(r"\D", "", key)) % FIFTH == 0) == dev]


def tab_persons(row: dict):
    """(names, ignored, kinds): spans of names with the leading honorific taken off, spans of
    pseudonyms and initials (neither a name to find nor a wrong mark), and {name: identifier_type}."""
    found, ignored, kinds = set(), set(), {}
    for mention in row["entity_mentions"]:
        if mention["entity_type"] != "PERSON":
            continue
        start, end = mention["start_offset"], mention["end_offset"]
        value = row["text"][start:end]
        title = _HONORIFIC.match(value)
        if title:
            start += title.end()
        value = row["text"][start:end].rstrip()
        end = start + len(value)
        if not value or _INITIALS.fullmatch(value):
            ignored.add((start, max(end, start + 1)))
            continue
        found.add((start, end))
        if kinds.get((start, end)) != "DIRECT":
            kinds[start, end] = mention["identifier_type"]
    return sorted(found), sorted(ignored), kinds


def _labels(text: str, spans) -> list[dict]:
    """A name of several words is a first name and a last name, as in Nemotron."""
    out = []
    for start, end in spans:
        cut = text.find(" ", start, end)
        if cut > 0:
            out += [{"start": start, "end": cut, "label": "first_name"},
                    {"start": cut + 1, "end": end, "label": "last_name"}]
        else:
            out.append({"start": start, "end": end, "label": "last_name"})
    return out


# Lines of the training part that are left out: they hold a pseudonym or initials, or a case cited
# by the name of a person that the annotators did not mark ("Osman v. the United Kingdom").
_CASE = re.compile(r" v\.? ")


# A name that starts with an initial.
_STARTS_INITIAL = re.compile(r"[^\W\d_]\.")


def tab_lines(dev: bool = False) -> list[tuple[str, list[dict]]]:
    """(line, spans) for training."""
    out = []
    for row in tab_documents(dev):
        found, ignored, _ = tab_persons(row)
        for offset, line in data.lines(row["text"]):
            end = offset + len(line)
            if any(a < end and b > offset for a, b in ignored) or _CASE.search(line):
                continue
            inside = [(a - offset, b - offset) for a, b in found if a >= offset and b <= end]
            # A line where a name starts with an initial is left out: "Mr S. Kaya" in the training
            # lines taught the rules that "U.S." in front of a capital word is part of a name.
            if any(_STARTS_INITIAL.match(line[a:b]) for a, b in inside):
                continue
            out.append((line, _labels(line, inside)))
    return out


# -- CUAD ----------------------------------------------------------------------

def cuad_contracts(dev: bool) -> list[tuple[str, str]]:
    """(title, text) of the development or the training part."""
    with open(data.DATA / "cuad" / "CUAD_v1.json", encoding="utf-8") as handle:
        entries = json.load(handle)["data"]
    return [(e["title"], e["paragraphs"][0]["context"])
            for i, e in enumerate(entries) if (i % FIFTH == FIFTH - 1) == dev]


_PARENTHESIS = re.compile(r"\([^()]{0,200}\)")
_QUOTED = re.compile(r"[\"\u201c]\s*([^\"\u201c\u201d()]{1,60}?)\s*[\"\u201d]")
_MEANS = re.compile(r"[\"\u201c]\s*([^\"\u201c\u201d]{1,60}?)\s*[\"\u201d]\s*(?:means|shall mean|shall have|refers to)")


def defined_terms(text: str) -> set[str]:
    """The terms a contract defines: quoted words in brackets, or in front of "means"."""
    found = [m.group(1) for bracket in _PARENTHESIS.findall(text) for m in _QUOTED.finditer(bracket)]
    found += [m.group(1) for m in _MEANS.finditer(text)]
    return {" ".join(t.split()).strip(" ,.;:").casefold() for t in found} - {""}


_WORD = re.compile("[" + "".join(sorted(names.LETTERS)) + "]+")
_PERSON_CUE = re.compile(
    r"(?i:\bby\s*:|\bname\s*:|/s/|\bsigned\b|\bsignature|\bwitness\b|\battn\b|\battention\b|\bnotary\b|"
    r"\bindividual\b|\bresiding\b|\besq\b|\bhonou?rable\b)|"
    r"\b(?:Mr|MR|Mrs|MRS|Ms|MS|Miss|Dr|DR|Prof|Sir|Judge|Justice)\b|"
    r"\b[A-Z]\. ?(?=[A-Z][a-z])"
)
MIN_BIRTHS = 200  # a given name known to the lists: this many births (Social Security or Ontario)


def given_names() -> set[str]:
    out = {w for w, n in data.ssa().items() if n >= MIN_BIRTHS}
    out |= {w for w, n in data.quebec().items() if n >= MIN_BIRTHS}
    out |= {w for w, n in data.ontario().items() if n >= MIN_BIRTHS}
    out |= set(data.census()[0])
    return out


def ordinary_words(contracts) -> set[str]:
    """Words that the contracts write in lower case at least as often as with a capital."""
    low: dict[str, int] = {}
    high: dict[str, int] = {}
    for _, text in contracts:
        for word in _WORD.findall(text):
            target = low if word.islower() else high
            key = names.fold(word)
            target[key] = target.get(key, 0) + 1
    return {w for w, n in low.items() if n >= high.get(w, 0)}


class NoPerson:
    """The rules by which a line of a contract is taken to hold no person:
    1. it has no signature label (By:, Name:, /s/, Signed, Witness, Attn ...), no honorific, not
       the word "individual" or "residing", and no initial in front of a capitalised word;
    2. none of its capitalised words is a given name of the name lists, unless the word is one of
       this contract's defined terms, or a word the contracts mostly write in lower case that does
       not stand right in front of a capitalised word of the surname list."""

    def __init__(self, contracts):
        self.first = given_names()
        self.last = {w for w, n in data.census2010().items() if n >= 500}
        self.ordinary = ordinary_words(contracts)

    def __call__(self, line: str, terms: set[str]) -> bool:
        if _PERSON_CUE.search(line):
            return False
        words = [(m.group(), m.start(), m.end()) for m in _WORD.finditer(line)]
        for i, (word, start, end) in enumerate(words):
            key = names.fold(word)
            if word.islower() or len(word) < 2 or key not in self.first or key in terms:
                continue
            if key not in self.ordinary:
                return False
            if i + 1 < len(words):
                after, at, _ = words[i + 1]
                folded = names.fold(after)
                if (line[end:at].strip() == "" and not after.islower() and folded in self.last
                        and folded not in self.ordinary and folded not in terms):
                    return False
        return True


def cuad_lines(count: int, seed: int = 3) -> list[tuple[str, list]]:
    """`count` lines without a person from the training contracts, drawn at random. Contracts'
    paragraphs are long, so each line is wrapped at a random width of 30 to 100 characters, as part
    of the other training text is."""
    contracts = cuad_contracts(dev=False)
    holds_none = NoPerson(contracts)
    rng = random.Random(seed)
    out, seen = [], set()
    for _, text in contracts:
        terms = defined_terms(text)
        for _, line in data.lines(text):
            width = rng.randint(30, 100) if rng.random() < 0.5 else None
            for _, piece in data.wrap(line, width) if width else [(0, line)]:
                piece = piece.strip()
                if len(_WORD.findall(piece)) >= 1 and piece not in seen and holds_none(piece, terms):
                    seen.add(piece)
                    out.append((piece, []))
    rng.shuffle(out)
    return out[:count]


if __name__ == "__main__":
    for dev in (False, True):
        print("dev" if dev else "train", "tab documents", len(tab_documents(dev)),
              "contracts", len(cuad_contracts(dev)))
    rows = tab_lines()
    print("tab training lines", len(rows), "with a name", sum(1 for r in rows if r[1]))
    lines = cuad_lines(10 ** 9)
    print("cuad lines without a person", len(lines))
    for line, _ in lines[:40]:
        print("   ", line[:150])
