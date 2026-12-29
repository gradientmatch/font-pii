"""Markdown tables from the score files."""
from bench import kinds, seen, sets
from bench.score import ratios

_FEW = 20
_FEW_SUB = 10  # sub-kinds with fewer details have no row
_SPLITS = (("way", "way of writing", "By way of writing"),
           ("names", "names", "Names by how the person was drawn"),
           ("sub", "sub-kind", "By sub-kind"),
           ("context", "context word", "By context word"),
           ("column", "column", "By column"),
           ("category", "category", "By category"),
           ("collection", "collection", "By collection"),
           ("source", "source", "By real or synthetic document"),
           ("doc_type", "document type", "By document type"),
           ("identifier", "need for masking", "By the annotators' need for masking"))
# Development parts; not reported.
_SKIP = ("formats-us-ca-dev", "emails-enron-dev", "court-tab-dev")
_DETECTOR_ORDER = ("pii-font-reference", "pii-font", "cloaked-sans-pii", "pii-font@80",
                   "cloaked-sans-pii@80", "presidio", "presidio-core", "presidio-canpii",
                   "presidio-canpii-core", "gliner-pii-small",
                   "gliner-pii-small-core", "gliner-nvidia", "gliner-nvidia-core")
_SAME_AS = ("pii-font-reference",)  # the detector of pii-font; not repeated in the headline


def table(header: list, rows: list[list]) -> str:
    lines = [header, ["---"] * len(header), *rows]
    return "\n".join("| " + " | ".join(str(c) for c in line) + " |" for line in lines)


def percent(value: float) -> str:
    return f"{100 * value:.1f}"


def _means(results: dict, total: int) -> list[str]:
    """Mean F1, recall and false marks per 1,000 words of one detector's sets."""
    cells = []
    for key, show in (("f1", percent), ("recall", percent),
                      ("false_marks_per_1000_words", lambda v: f"{v:.1f}")):
        value = show(sum(r["scores"][key] for r in results.values()) / len(results))
        cells.append(value if len(results) == total else f"({value}, {len(results)} sets)")
    return cells


def _headline(scores: dict, columns: list[str], scope: str = "headline") -> str:
    """One row per detector: F1 on the sets `columns`, and means over the sets of `scope`."""
    total = sum(s not in _SKIP and info.scope == scope for s, info in sets.SETS.items())
    rows = []
    for detector, results in scores.items():
        results = {s: r for s, r in results.items() if s in columns}
        if detector in _SAME_AS or not results:
            continue
        cells = [percent(results[s]["scores"]["f1"]) if s in results else "-" for s in columns]
        rows.append([detector, *cells, *_means(results, total)])
    header = ["detector", *columns, "mean F1", "mean recall", "mean false marks / 1,000 words"]
    return table(header, rows)


def _scores_table(set_id: str, scores: dict) -> str:
    named = sets.SETS[set_id].names_only
    header = ["detector", "recall", "precision", "F1", "leak", "over-marking / 1,000",
              "false marks / 1,000 words", "hidden / part / missed", "right / ignored / false"]
    if named:
        header += ["exact name P", "exact name R", "exact name F1"]
    rows = []
    for detector, results in scores.items():
        if set_id not in results:
            continue
        s = results[set_id]["scores"]
        row = [detector, percent(s["recall"]), percent(s["precision"]), percent(s["f1"]),
               percent(s["leak"]), f"{s['over_marking']:.1f}",
               f"{s['false_marks_per_1000_words']:.1f}",
               f"{s['hidden']} / {s['part']} / {s['missed']}",
               f"{s['right']} / {s['ignored']} / {s['false']}"]
        if named:
            row += [percent(s[k]) for k in ("name_precision", "name_recall", "name_f1")]
        rows.append(row)
    return table(header, rows)


def _kind_cell(tally: dict) -> str:
    return " / ".join(percent(tally[k] / tally["count"]) for k in ("hidden", "part", "missed"))


def _kind_table(set_id: str, scores: dict) -> str:
    """Per kind the share hidden, part and missed; rare kinds are pooled."""
    here = {d: r[set_id]["scores"]["kinds"] for d, r in scores.items() if set_id in r}
    counts = {}
    for tallies in here.values():
        counts.update({k: t["count"] for k, t in tallies.items()})
    shown = [k for k in kinds.KINDS if counts.get(k, 0) >= _FEW]
    rows = [[k, counts[k], *[_kind_cell(t[k]) for t in here.values()]] for k in shown]
    rare = [k for k in counts if k not in shown]
    if rare:
        pooled = [{f: sum(t[k][f] for k in rare) for f in ("count", "hidden", "part", "missed")}
                  for t in here.values()]
        label = f"kinds with fewer than {_FEW} ({', '.join(sorted(rare))})"
        rows.append([label, pooled[0]["count"], *[_kind_cell(p) for p in pooled]])
    return table(["kind", "details", *here], rows)


def _split_tables(set_id: str, scores: dict) -> list[str]:
    """Per value of each split the share fully hidden; nothing for a set without splits."""
    here = {d: r[set_id]["scores"].get("splits", {}) for d, r in scores.items() if set_id in r}
    text = []
    for split, column, title in _SPLITS:
        counts = {}
        for splits in here.values():
            counts.update({value: t["count"] for value, t in splits.get(split, {}).items()})
        if not counts:
            continue
        least = _FEW_SUB if split == "sub" else 1
        shown = sorted(value for value in counts if counts[value] >= least)
        rows = [[value, counts[value],
                 *[_hidden_cell(splits.get(split, {}).get(value)) for splits in here.values()]]
                for value in shown]
        text += [f"{title}, % fully hidden:", table([column, "details", *here], rows)]
        if len(shown) < len(counts):
            text.append(f"Sub-kinds with fewer than {least} details are left out.")
    return text


def _hidden_cell(tally: dict | None) -> str:
    return percent(tally["hidden"] / tally["count"]) if tally else "-"


def _lookalike_table(set_id: str, scores: dict) -> list[str]:
    """Per column how many ordinary look-alike cells each tool marked."""
    here = {d: r[set_id]["scores"].get("lookalikes", {})
            for d, r in scores.items() if set_id in r}
    counts = {}
    for tallies in here.values():
        counts.update({column: t["count"] for column, t in tallies.items()})
    if not counts:
        return []

    def cell(marked: int, count: int) -> str:
        return f"{marked} ({percent(marked / count)}%)"

    rows = [[column, counts[column],
             *[cell(t[column]["marked"], counts[column]) for t in here.values()]]
            for column in sorted(counts)]
    total = sum(counts.values())
    rows.append(["all", total,
                 *[cell(sum(c["marked"] for c in t.values()), total) for t in here.values()]])
    return ["Look-alike cells that were marked:", table(["column", "cells", *here], rows)]


def _set_section(set_id: str, scores: dict) -> str:
    first = next(r[set_id] for r in scores.values() if set_id in r)
    s, info = first["scores"], sets.SETS[set_id]
    text = [f"{'##' if info.scope == 'headline' else '###'} {set_id}",
            f"{info.description}; licence {info.licence}. {first['documents']} documents, "
            f"{s['core']} core details, {s['words']} words."
            + (" Name-only set." if info.names_only else "")]
    if info.part_of:
        text.append("A part of a larger set: its predictions are cut out of those for the whole, "
                    "so time per document is not measured.")
    notes = first.get("notes", {})
    if notes.get("unmapped"):
        labels = ", ".join(f"{k} ({v})" for k, v in notes["unmapped"].items())
        text.append(f"Labels counted as `other` for want of a mapping: {labels}.")
    if notes.get("entities_not_found"):
        text.append(f"{notes['entities_not_found']} of {notes['entities']} labelled entity "
                    "strings were not found in their text.")
    text += [_scores_table(set_id, scores),
             seen.note(set_id, [d for d, r in scores.items() if set_id in r]),
             "Per kind, % hidden / part / missed:",
             _kind_table(set_id, scores),
             *_split_tables(set_id, scores),
             *_lookalike_table(set_id, scores)]
    return "\n\n".join(text)


def _headline_parts(scores: dict, columns: list[str]) -> list[str]:
    if not columns:
        return []
    return ["## Headline: F1 by set, business and legal documents",
            _headline(scores, columns),
            "The headline means average these sets, each detector over those it has run on: "
            f"{', '.join(columns)}.",
            "Means in brackets cover only the sets that detector has run on, so they cannot be "
            "compared across different numbers of sets. A headline set of section 4 without a "
            "column has not been run; the other sets have tables of their own below."]


def _general_parts(scores: dict, general: list[str]) -> list[str]:
    if not general:
        return []
    return ["## General text: posts and Wikipedia",
            "The font is made for business and legal documents. These sets of social-media posts "
            "and Wikipedia sentences are scored in the same way and have a mean of their own; they "
            "do not count in the headline. BENCHMARK.md says when and why this was decided.",
            _headline(scores, general, "general"),
            *[_set_section(s, scores) for s in general]]


def _extra_parts(scores: dict, extra: list[str]) -> list[str]:
    if not extra:
        return []
    return ["## Extra sets",
            "These sets are scored in the same way but are not part of the headline mean; "
            "BENCHMARK.md says why.",
            *[_set_section(s, scores) for s in extra]]


def _outside_parts(scores: dict, outside: list[str]) -> list[str]:
    if not outside:
        return []
    return ["## Outside the font's scope",
            "The font is made for business and legal documents, so sets of technical material "
            "are apart: they are scored in the same way and do not count in the headline; "
            "BENCHMARK.md says when and why this was decided.",
            *[_set_section(s, scores) for s in outside]]


def _speed(results) -> str:
    """Words per second over the results that were timed."""
    timed = [r for r in results if r["seconds"] is not None]
    if not timed:
        return "not measured"
    seconds = sum(r["seconds"] for r in timed)
    return f"{sum(r['scores']['words'] for r in timed) / seconds:,.0f}" if seconds else "-"


def _cost(scores: dict) -> str:
    rows = []
    for detector, results in scores.items():
        any_result = next(iter(results.values()))
        described = any_result["detector"]
        rows.append([detector, ", ".join(described["files"]) or "-",
                     f"{described['size_bytes'] / 1000:.1f}",
                     _speed(results.values()),
                     described["version"], described["settings"]])
    machines = sorted({r["machine"] for results in scores.values() for r in results.values()})
    header = ["detector", "files", "size, kB", "words / s", "version", "settings"]
    return f"Machine: {'; '.join(machines)}.\n\n" + table(header, rows)


def render(found: list[dict]) -> str:
    """The results file from the contents of the score files."""
    order = {name: i for i, name in enumerate(_DETECTOR_ORDER)}
    scores: dict[str, dict] = {}
    found = [r for r in found if not r.get("partial")]
    for result in sorted(found, key=lambda r: order.get(r["detector_name"], len(order))):
        if result["set"] in _SKIP:
            continue
        result["scores"].update(ratios(result["scores"]))
        scores.setdefault(result["detector_name"], {})[result["set"]] = result
    scored = [s for s in sets.SETS if any(s in r for r in scores.values())]
    columns, general, extra, outside = ([s for s in scored if sets.SETS[s].scope == scope]
                                        for scope in ("headline", "general", "extra", "outside"))
    parts = ["# Benchmark results",
             "The rules are in [BENCHMARK.md](BENCHMARK.md). Shares are percentages.",
             *_headline_parts(scores, columns),
             "Under each set's table is what is known about what each tool saw in training.",
             *[_set_section(s, scores) for s in columns],
             *_general_parts(scores, general),
             *_extra_parts(scores, extra),
             *_outside_parts(scores, outside),
             "## Size and speed",
             _cost(scores)]
    return "\n\n".join(parts) + "\n"
