"""Scores what a tool would hide against the labelled details (docs/BENCHMARK.md, section 3)."""
import re
from dataclasses import dataclass

from bench.kinds import KINDS

# What a tool that gives no kinds may hide on a name-only set without gain or loss.
_TOPS = "com|org|net|edu|gov|ca|us|uk|io|co|ly|me|info|biz|tv|de|fr|au|in|be|gl|gd|fm"
_NOT_NAMES = tuple(re.compile(p, re.I) for p in (
    r"(?:https?://|www\.)\S+",
    rf"(?<![\w.@-])(?:[a-z0-9-]+\.)+(?:{_TOPS})(?![\w-])(?:/\S*)?",
    r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+",
    r"(?<!\w)@\w+",
    r"(?<!\w)#\w+",
    r"\d{5,}",
))


@dataclass(frozen=True)
class Detail:
    """One labelled detail; its verdict comes from kinds.KINDS."""
    start: int
    end: int
    kind: str
    tags: tuple[tuple[str, str], ...] = ()  # (split, value) pairs the results are given apart for


@dataclass
class Doc:
    """One document of a set with its labelled details."""
    id: str
    text: str
    details: list[Detail]


def merge(ranges) -> list[tuple[int, int, str | None]]:
    """Overlapping or touching (start, end, kind) ranges become one; empty ones are left out."""
    out = []
    for start, end, kind in sorted(ranges, key=lambda r: (r[0], r[1])):
        if end <= start:
            continue
        if out and start <= out[-1][1]:
            first, last, before = out[-1]
            out[-1] = (first, max(last, end), _join_kinds(before, kind))
        else:
            out.append((start, end, kind))
    return out


def _join_kinds(a: str | None, b: str | None) -> str | None:
    if a is None or b is None:
        return None
    return "name" if a == b == "name" else "detail"


def merge_names(text: str, details: list[Detail]) -> list[Detail]:
    """Gold details in text order; names with only spaces or tabs between them are one detail,
    and so are overlapping details of one kind. Names on different lines stay apart.
    A joined detail keeps the tags of its first part."""
    out: list[Detail] = []
    last: dict[str, int] = {}  # kind -> place in `out` of its latest detail
    for d in sorted(details, key=lambda d: (d.start, d.end, d.kind)):
        at = last.get(d.kind)
        if at is not None:
            before = out[at]
            gap = text[before.end:d.start]
            if d.start < before.end or (d.kind == "name" and not gap.strip(" \t")):
                out[at] = Detail(before.start, max(before.end, d.end), d.kind, before.tags)
                continue
        last[d.kind] = len(out)
        out.append(d)
    return out


def _counted(text: str, start: int, end: int) -> list[int]:
    """The places of the letters and digits in text[start:end]."""
    return [i for i in range(start, end) if text[i].isalnum()]


def _verdicts(doc: Doc, patterns) -> tuple[set[int], set[int]]:
    """The counted characters that are core, and those that are optional and not core."""
    core, optional = set(), set()
    sets = {"core": core, "optional": optional}
    for d in doc.details:
        if KINDS[d.kind] in sets:  # the other verdict, "ordinary", is left ordinary
            sets[KINDS[d.kind]].update(_counted(doc.text, d.start, d.end))
    for pattern in patterns:
        for match in pattern.finditer(doc.text):
            optional.update(_counted(doc.text, *match.span()))
    return core, optional - core


def _trim(text: str, start: int, end: int) -> tuple[int, int] | None:
    """The range without spaces and punctuation at both ends."""
    places = _counted(text, start, end)
    return (places[0], places[-1] + 1) if places else None


def _empty_counts() -> dict:
    keys = """core hidden part missed right ignored false core_chars core_chars_visible
    ordinary_chars ordinary_chars_hidden words"""
    return {**{k: 0 for k in keys.split()}, "kinds": {}, "splits": {}, "lookalikes": {},
            "names": {"found": 0, "missed": 0, "false": 0}}


def _tally(tallies: dict, key: str, outcome: str) -> None:
    tally = tallies.setdefault(key, {"count": 0, "hidden": 0, "part": 0, "missed": 0})
    tally["count"] += 1
    tally[outcome] += 1


def _score_details(counts: dict, doc: Doc, hidden: set[int]) -> None:
    for d in doc.details:
        places = _counted(doc.text, d.start, d.end)
        if KINDS[d.kind] != "core" or not places:
            continue
        caught = sum(i in hidden for i in places)
        outcome = "hidden" if caught == len(places) else "part" if caught else "missed"
        _tally(counts["kinds"], d.kind, outcome)
        for split, value in d.tags:
            _tally(counts["splits"].setdefault(split, {}), value, outcome)
        counts["core"] += 1
        counts[outcome] += 1


def _count_lookalikes(counts: dict, doc: Doc, hidden: set[int]) -> None:
    """Per column, how many of the ordinary cells made to look like a detail were marked."""
    for d in doc.details:
        places = _counted(doc.text, d.start, d.end)
        if KINDS[d.kind] != "ordinary" or not places:
            continue
        column = dict(d.tags).get("column", d.kind)
        tally = counts["lookalikes"].setdefault(column, {"count": 0, "marked": 0})
        tally["count"] += 1
        tally["marked"] += any(i in hidden for i in places)


def _score_mark(counts: dict, places: list[int], core: set[int], optional: set[int]) -> None:
    in_core = sum(i in core for i in places)
    in_optional = sum(i in optional for i in places)
    if in_core and 2 * (in_core + in_optional) >= len(places):
        counts["right"] += 1
    elif 2 * in_optional >= len(places):
        counts["ignored"] += 1
    else:
        counts["false"] += 1


def _score_exact_names(counts: dict, doc: Doc, marks) -> None:
    gold = {_trim(doc.text, d.start, d.end) for d in doc.details if d.kind == "name"} - {None}
    skipped = [m.span() for pattern in _NOT_NAMES for m in pattern.finditer(doc.text)]
    found = set()
    for start, end, kind in marks:
        span = _trim(doc.text, start, end)
        if span is None:
            continue
        if kind is None and any(a <= span[0] and span[1] <= b for a, b in skipped):
            continue
        found.add(span)
    counts["names"]["found"] += len(gold & found)
    counts["names"]["missed"] += len(gold - found)
    counts["names"]["false"] += len(found - gold)


def _score_doc(counts: dict, doc: Doc, ranges, names_only: bool, patterns) -> None:
    for start, end, _ in ranges:
        if not 0 <= start <= end <= len(doc.text):
            raise ValueError(f"range {start}-{end} is outside document {doc.id}")
    if names_only:
        ranges = [r for r in ranges if r[2] != "detail"]
    marks = merge(ranges)
    core, optional = _verdicts(doc, patterns)
    hidden: set[int] = set()
    for start, end, _ in marks:
        places = _counted(doc.text, start, end)
        if places:
            hidden.update(places)
            _score_mark(counts, places, core, optional)
    _score_details(counts, doc, hidden)
    _count_lookalikes(counts, doc, hidden)
    every = set(_counted(doc.text, 0, len(doc.text)))
    ordinary = every - core - optional
    counts["core_chars"] += len(core)
    counts["core_chars_visible"] += len(core - hidden)
    counts["ordinary_chars"] += len(ordinary)
    counts["ordinary_chars_hidden"] += len(ordinary & hidden)
    counts["words"] += len(doc.text.split())
    if names_only:
        _score_exact_names(counts, doc, marks)


def _share(part: int, whole: int) -> float:
    return part / whole if whole else 0.0


def _f1(precision: float, recall: float) -> float:
    return 2 * precision * recall / (precision + recall) if precision + recall else 0.0


def ratios(counts: dict) -> dict:
    """The scores of section 3 from counts; a share of nothing is 0."""
    recall = _share(counts["hidden"], counts["core"])
    precision = _share(counts["right"], counts["right"] + counts["false"])
    names = counts["names"]
    name_recall = _share(names["found"], names["found"] + names["missed"])
    name_precision = _share(names["found"], names["found"] + names["false"])
    return {
        "recall": recall,
        "precision": precision,
        "f1": _f1(precision, recall),
        "leak": _share(counts["core_chars_visible"], counts["core_chars"]),
        "over_marking": 1000 * _share(counts["ordinary_chars_hidden"], counts["ordinary_chars"]),
        "false_marks_per_1000_words": 1000 * _share(counts["false"], counts["words"]),
        "name_recall": name_recall,
        "name_precision": name_precision,
        "name_f1": _f1(name_precision, name_recall),
    }


def score_set(docs: list[Doc], predictions, names_only: bool = False) -> dict:
    """Counts and scores of one tool on one set; `predictions` has one range list per document."""
    if len(docs) != len(predictions):
        raise ValueError(f"{len(docs)} documents, {len(predictions)} predictions")
    no_kinds = any(kind is None for ranges in predictions for _, _, kind in ranges)
    patterns = _NOT_NAMES if names_only and no_kinds else ()
    counts = _empty_counts()
    for doc, ranges in zip(docs, predictions):
        _score_doc(counts, doc, ranges, names_only, patterns)
    return {**counts, **ratios(counts)}
