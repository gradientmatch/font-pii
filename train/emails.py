"""Real business e-mail with labelled person names, for a fourth learning step (train/learn.py).

The development part of the Enron e-mail name sets (bench/sets.py, "emails-enron-dev") is read,
and no other part of them. A third of the mailboxes is held back to choose the number of rules on
(train/emails_test.py); the rules learn from the rest. The word list, the endings and the word
classes never learn from these lines.
"""
import hashlib
import multiprocessing
import random
import re
import string
import zlib
from pathlib import Path

import numpy as np

from bench import sets
from train import augment, data, wordlist

SET = "emails-enron-dev"
HELD_BACK = 3  # one mailbox in so many is held back
SWAPPED_COPIES = 4  # copies of the lines with a name or a code, with drawn ones, in the cache
SEED = 150  # of the drawn names and codes
_ID = re.compile(SET + r"-(?:meetings|random)-([^_]+)_.*")
# A word of a name, apostrophes and hyphens inside it included.
_WORD = re.compile(r"[^\W\d_]+(?:['\u2019-][^\W\d_]+)*")
_POSSESSIVE = re.compile(r"['\u2019][sS]$")
# Words of a labelled name that are never a surname and are never swapped.
_SUFFIXES = {"jr", "sr", "ii", "iii", "iv"}

# A directory address writes codes behind a name ("/HOU/ZQX@ZQX"). The swapped copies draw other
# ones, so that the rules learn the shape of such an address and not the codes of one company.
_SEG = r"[^\W\d_]\w*"
_CODE_RUN = re.compile(rf"(?:/{_SEG})+(?:@{_SEG})?|@{_SEG}")
_SEGMENT = re.compile(_SEG)
# A detail of the oracle that may hold a code run: "ZQX@ZQX", not an address with a dot in it.
_CODE_DETAIL = re.compile(rf"(?:{_SEG})?(?:/{_SEG})*@{_SEG}(?:-{_SEG})*\.?")
_DOTTED = re.compile(r"\.[^\W\d_]")  # a domain or a file name
# Codes to draw from, none taken from an e-mail: those a word list is likely to know, ...
KNOWN_CODES = (
    "NYC TOR CHI LA SF BOS DAL DEN SEA ATL MIA PHX CAL VAN MTL OTT LON PAR TOK SIN HK SYD BER MAD ROM "
    "NA EU SA APAC EMEA US UK CA MX DE FR JP AU East West North South Central "
    "Corp Legal Finance Sales Trading Marketing Research Support Tax Audit Credit Risk Admin HR IT Ops "
    "Accounting Treasury Payroll Planning Design Energy Power Gas Retail Wholesale Global Canada Europe "
    "Services Group Office Staff Exchange Mail"
).split()
# ... made-up words that it cannot know, and random capitals (_drawn_code).
INVENTED_CODES = (
    "Orvane Halden Kestrel Norvik Brisko Calvera Dunmar Elvetra Fenwyk Galdor Hestrin Ivorra Jaskel "
    "Korvath Lumetra Marrick Nolvane Ostrel Pelmora Quorvin Ravelin Sorvino Tarnwick Ulmera Vantrel "
    "Wexford Xandor Yarvik Zephrin Ardesco Belcrof Cindral Dravik Esmora Faldren Gorvane Hulmet Istrane "
    "Jorvell Kelvarn Lorimax Merrovin Nisbeck Ombrell Pranzo Quelda Rostane Silvark Trevan Umbrik "
    "Velmora Wrenfold Xelvin Yoldas Zandrel Averon Brimlow Corvid Delmara Eskara Fjordan Grelling "
    "Hartuna Ilvenne Kaspro Lendrit Morvane Nubrelle Ovanta Pellidor Rigsby Skellan Tovrik Vessant "
    "Wyndmere Zorvan Brakton Cresmo Dovetal Ferrostan Glenmarq"
).split()


def mailbox(doc_id: str) -> str:
    """The mailbox of an e-mail: the text between the collection and the first underscore."""
    match = _ID.fullmatch(doc_id)
    if not match:
        raise ValueError(f"not the id of an {SET} e-mail: {doc_id!r}")
    return match.group(1)


def held_back(doc_id: str) -> bool:
    """By mailbox, so that one person's e-mails are on the same side in both collections."""
    return zlib.crc32(mailbox(doc_id).encode()) % HELD_BACK == 0


def docs(held: bool) -> list:
    """The bench documents of one side, in the loader's order."""
    return [doc for doc in sets.load(SET) if held_back(doc.id) == held]


def documents(held: bool) -> list[tuple[str, str, list[tuple[int, int]]]]:
    """(id, text, name spans) of one side."""
    return [(doc.id, doc.text, [(d.start, d.end) for d in doc.details if d.kind == "name"])
            for doc in docs(held)]


def _words(text: str, start: int, end: int) -> list[dict]:
    """The words of one labelled name, each a first or a last name. In "Surname, Given" the words
    in front of the comma are surnames; otherwise the last of several words is one, if it is not
    an initial."""
    found = [(start + m.start(), start + m.start() + len(_POSSESSIVE.sub("", m.group())))
             for m in _WORD.finditer(text[start:end])]
    plain = [(a, b) for a, b in found if text[a:b].lower() not in _SUFFIXES]
    comma = text.find(",", start, end)
    if comma >= 0 and any(a > comma for a, _ in plain):
        last = [(a, b) for a, b in plain if b <= comma and b - a > 1]
    else:
        last = plain[-1:] if len(plain) > 1 and plain[-1][1] - plain[-1][0] > 1 else []
    return [{"start": a, "end": b, "label": "last_name" if (a, b) in last else "first_name"} for a, b in found]


def cut(documents, most: int | None = None) -> list[tuple[str, list[dict]]]:
    """(line, spans) of the documents, the spans relative to their line. A name that runs over a
    line break is cut there. Lines without a visible character are left out, and, with `most`,
    the same line text after that many times."""
    out, seen = [], {}
    for _, text, spans in documents:
        words = [word for start, end in spans for word in _words(text, start, end)]
        for offset, line in data.lines(text):
            if not line.strip():
                continue
            seen[line] = seen.get(line, 0) + 1
            if most and seen[line] > most:
                continue
            out.append((line, [dict(w, start=w["start"] - offset, end=w["end"] - offset)
                               for w in words if offset <= w["start"] < offset + len(line)]))
    return out


def lines(held: bool) -> list[tuple[str, list[dict]]]:
    """The lines of one side. On the learning side one text is kept at most twice: quoted replies
    and standard headers repeat a lot."""
    return cut(documents(held), None if held else 2)


def _one_word(pool, rng: random.Random, kind: int) -> str:
    """A drawn name of one word, so that the swapped name keeps the form of the old one."""
    for _ in range(50):
        name = pool.draw(rng, kind)
        if " " not in name:
            return name
    return name.split()[-1]


def _cased(new: str, old: str) -> str:
    new = augment._cased(new, old)
    return new[0].upper() + new[1:] if old[0].isupper() else new


def code_segments(line: str, spans: list[dict]) -> list[tuple[int, int]]:
    """(start, end) of every code of the directory addresses in a line. A run of codes
    ("/ZQX/ZQX@ZQX", "@ZQX") stands right behind a name; a group mailbox ("Desk/NA/Corp@Corp")
    has one with "/" and "@" behind a word. Links, paths, dates and e-mail addresses are none."""
    ends = {s["end"] for s in spans}
    named = [m for end in sorted(ends) if (m := _CODE_RUN.match(line, end))]
    group = [m for m in _CODE_RUN.finditer(line)
             if "/" in m.group() and "@" in m.group() and line[:m.start()][-1:].isalpha()]
    if not (named or group):
        return []
    details = data.taken_spans(line)

    def counts(m) -> bool:
        a, b = m.span()
        before = re.search(r"\S*$", line[:a]).group().lower()
        if _DOTTED.match(line, b) or "://" in before or "www." in before:
            return False
        if a not in ends and _DOTTED.search(before):
            return False
        if any(s["start"] < b and s["end"] > a for s in spans):
            return False
        return all(y <= a or x >= b or _CODE_DETAIL.fullmatch(line[x:y].strip()) for x, y in details)

    return sorted({code.span() for m in named + group if counts(m)
                   for code in _SEGMENT.finditer(line, *m.span())})


def _drawn_code(rng: random.Random) -> str:
    """A code of one of three kinds, so that no class of word tells a code from anything else."""
    kind = rng.randrange(3)
    if kind < 2:
        return rng.choice((KNOWN_CODES, INVENTED_CODES)[kind])
    parts = 2 if rng.random() < 0.2 else 1
    return "_".join("".join(rng.choices(string.ascii_uppercase, k=rng.randint(2, 5))) for _ in range(parts))


def _formed(code: str, old: str) -> str:
    """The code in the letter form of the old one: capitals, Capitalised, lower or mixed case."""
    if old.isupper():
        return code.upper()
    if old[0].isupper() and old[1:] == old[1:].lower():
        return code.capitalize()
    low = code.lower()
    if old.islower():
        return low
    # Mixed case: one capital inside, at a letter at or behind the middle.
    at = next((i for i in range(max(1, len(low) // 2), len(low)) if low[i].isalpha()), len(low) - 1)
    return low[:at] + low[at].upper() + low[at + 1:]


def _swap(line: str, spans: list[dict], codes, rng: random.Random, pool):
    """One line with its names and codes replaced; initials and suffixes stay."""
    def changes(word):
        return len(word) > 1 and word.lower() not in _SUFFIXES

    mapping: dict[str, str] = {}
    # Surnames first: a word that is a surname anywhere in the line is replaced by one everywhere.
    for span in sorted(spans, key=lambda s: s["label"] != "last_name"):
        word = line[span["start"]:span["end"]]
        if changes(word) and word.lower() not in mapping:
            mapping[word.lower()] = _one_word(pool, rng, int(span["label"] == "last_name"))
    drawn: dict[str, str] = {}
    edits = []  # (start, end, new text, label of a name or None)
    for span in spans:
        word = line[span["start"]:span["end"]]
        value = _cased(mapping[word.lower()], word) if changes(word) else word
        edits.append((span["start"], span["end"], value, span["label"]))
    for a, b in codes:
        old = line[a:b]
        if old.lower() not in drawn:
            drawn[old.lower()] = _drawn_code(rng)
        edits.append((a, b, _formed(drawn[old.lower()], old), None))
    out, new_spans, at = "", [], 0
    for start, end, value, label in sorted(edits):
        out += line[at:start]
        if label:
            new_spans.append({"start": len(out), "end": len(out) + len(value), "label": label})
        out += value
        at = end
    return out + line[at:], new_spans


def swapped(lines, rng: random.Random, pool) -> list[tuple[str, list[dict]]]:
    """The lines that hold a name or a directory code, each with its names replaced by drawn US and
    Canadian names and its codes by drawn codes. The number of words, their order and their letter
    case stay."""
    out = []
    for line, spans in lines:
        codes = code_segments(line, spans)
        if spans or codes:
            out.append(_swap(line, spans, codes, rng, pool))
    return out


# -- arrays for the learner -----------------------------------------------------

def cache() -> dict:
    """Arrays with a vocabulary of their own: "lines" (the learning lines as they are), "swapped"
    (SWAPPED_COPIES copies of those with a name or a code, with drawn ones) and "held" (the held-back
    lines). The file is named after the text of this file, so a change here makes new lines."""
    def build():
        learning = lines(False)
        pool, rng = augment.Pool(), random.Random(SEED)
        copies = [row for _ in range(SWAPPED_COPIES) for row in swapped(learning, rng, pool)]
        rows = {"lines": learning, "swapped": copies, "held": lines(True)}
        words: dict[str, int] = {}
        with multiprocessing.Pool() as workers:
            out = {name: augment._collect(words, [(t, s, None) for t, s in found], workers)
                   for name, found in rows.items()}
        out["vocab"] = list(words)
        return out

    digest = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:8]
    return augment._kept(f"emails-{digest}.pkl", build)


# Document numbers: copy i of the lines as they are has _AS_THEY_ARE + 10 i, which no other set
# takes (train/contracts.py ends its numbers in 1, 2 or 3).
_AS_THEY_ARE, _SWAPPED = 150, 155


def add(corpus: dict, copies: int = 0, swapped: int = 0) -> dict:
    """The corpus with the e-mail lines: `copies` copies of the learning lines as they are and
    `swapped` copies with drawn names and codes. Only the rules and starting flags learn from them."""
    from train.limits import keep  # train.limits imports train.learn, which imports this module

    if not (copies or swapped):
        return corpus
    assert 0 <= swapped <= SWAPPED_COPIES
    extra = cache()
    words = {w: i for i, w in enumerate(corpus["vocab"])}
    remap = np.array([words.setdefault(w, len(words)) for w in extra["vocab"]], np.int32)

    def part(arrays, number):
        word = arrays["word"]
        return dict(arrays, word=np.where(word >= 0, remap[np.maximum(word, 0)], word).astype(np.int32),
                    doc=arrays["doc"] + number * 1_000_000)

    wanted = [part(extra["lines"], _AS_THEY_ARE + 10 * i) for i in range(copies)]
    if swapped:
        a = extra["swapped"]
        rows = int(a["doc"].max() + 1) * swapped // SWAPPED_COPIES
        wanted.append(part(keep(a, a["doc"] < rows), _SWAPPED))
    out = dict(corpus, vocab=list(words))
    for arrays in wanted:
        out["extra"] = arrays if out.get("extra") is None else wordlist.joined(out["extra"], arrays)
    return out
