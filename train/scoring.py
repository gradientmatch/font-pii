"""Scoring (docs/NAMES.md). Names are compared as character spans of whole documents."""
import re

_BETWEEN = re.compile(r"[ \t]+(?:[A-Z]\.?[ \t]+)?")


def merge_gold(text: str, spans: list[dict]) -> list[tuple[int, int]]:
    """A first name and the last name next to it are one name (as in dataset_stats.py)."""
    names = sorted(
        (s["start"], s["end"]) for s in spans if s["label"] in ("first_name", "last_name")
    )
    merged: list[tuple[int, int]] = []
    for start, end in names:
        if merged and _BETWEEN.fullmatch(text[merged[-1][1]:start]):
            merged[-1] = (merged[-1][0], end)
        else:
            merged.append((start, end))
    return merged


def score(texts, gold, predicted, unseen=None) -> dict:
    """gold and predicted: one list of (start, end) per document.

    unseen: optional function(name text) -> True if none of its words occur in training.
    """
    found = missed = false = words = name_chars = hidden = 0
    unseen_total = unseen_found = 0
    for text, want, got in zip(texts, gold, predicted):
        want_set, got_set = set(want), set(got)
        hit = want_set & got_set
        found += len(hit)
        missed += len(want_set - hit)
        false += len(got_set - hit)
        words += len(text.split())
        covered = set()
        for start, end in got_set:
            covered.update(range(start, end))
        for start, end in want_set:
            name_chars += end - start
            hidden += sum(i in covered for i in range(start, end))
            if unseen is not None and unseen(text[start:end]):
                unseen_total += 1
                unseen_found += (start, end) in hit
    precision = found / (found + false) if found + false else 0.0
    recall = found / (found + missed) if found + missed else 0.0
    return {
        "names": found + missed, "found": found, "missed": missed, "false": false,
        "precision": precision, "recall": recall,
        "f1": 2 * precision * recall / (precision + recall) if found else 0.0,
        "coverage": hidden / name_chars if name_chars else 0.0,
        "false_per_1000": 1000 * false / words if words else 0.0,
        "unseen_names": unseen_total,
        "unseen_recall": unseen_found / unseen_total if unseen_total else 0.0,
    }


HEADER = (
    "| model | names | found | missed | false | precision | recall | F1 | chars hidden "
    "| false /1000 words | unseen names | unseen recall |\n"
    "|---|---|---|---|---|---|---|---|---|---|---|---|"
)


def row(label: str, r: dict) -> str:
    return (
        f"| {label} | {r['names']} | {r['found']} | {r['missed']} | {r['false']} "
        f"| {r['precision']:.1%} | {r['recall']:.1%} | {r['f1']:.1%} | {r['coverage']:.1%} "
        f"| {r['false_per_1000']:.2f} | {r['unseen_names']} | {r['unseen_recall']:.1%} |"
    )
