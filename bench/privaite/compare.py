"""Compare this project's font with the systems of the outside benchmark and write
docs/PRIVAITE-BENCH.md.

The benchmark's own report needs all eight of its corpora. One of them, PIILO, can only be had
with a personal Kaggle login, so this script makes the same comparison over the other seven, for
every system, from the outcomes stored in the benchmark's `results/runs/`. Scoring, averaging
and intervals are the benchmark's own functions, unchanged.

    data/external/privaite-bench/.venvs/harness/bin/python bench/privaite/compare.py
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
BENCH = PROJECT / "data" / "external" / "privaite-bench"
sys.path.insert(0, str(BENCH))

import numpy as np
from pbench import report
from pbench.corpus import read_jsonl
from pbench.registry import BY_NAME, SYSTEMS
from pbench.score import BOOT, SEED, as_matrix, corpus_metrics, score_doc
from pbench.sources import CORPORA, INFO

OUT = PROJECT / "docs" / "PRIVAITE-BENCH.md"
OURS = ("pii_font", "pii_font_reference")
MAIN = "pii_font"
SEVEN = [c for c in report.CORPUS_ORDER if c != "piilo"]
REAL = [c for c in SEVEN if INFO[c]["real"]]  # TAB and MAPA
TRAINED = ("tab", "nemotron", "gretel_en")  # this project's name model saw their training parts
UNSEEN = [c for c in SEVEN if c not in TRAINED]
NO_PRIVY = [c for c in SEVEN if c != "privy"]  # privy is developer formats, outside the scope
LEADER_METRIC = "protected_direct"


def score(docs_by_corpus: dict) -> tuple[dict, dict]:
    """Every system with an outcome for every document, over these documents; the same steps
    as `pbench.report.text_results`, with the list of corpora given."""
    rng = np.random.default_rng(SEED)
    idx = {c: rng.integers(0, len(d), size=(BOOT, len(d))) for c, d in docs_by_corpus.items()}
    out, unranked = {}, {}
    for spec in SYSTEMS:
        if not spec.text:
            continue
        mats, per_corpus, times, errors, missing = {}, {}, [], 0, 0
        for corpus, docs in docs_by_corpus.items():
            records = report._records(report.RUNS / spec.name / f"{corpus}.jsonl")
            scores = []
            for doc in docs:
                record = records.get(doc.id)
                if record is None:
                    missing += 1
                    spans = None
                elif record.get("sha256") != doc.sha256:
                    raise ValueError(f"{spec.name}/{corpus}/{doc.id}: text hash changed, rerun")
                else:
                    spans = record.get("spans")
                    if "error" in record:
                        errors += 1
                    else:
                        times.append(record["ms"])
                scores.append(score_doc(doc, spans)[0])
            mats[corpus] = as_matrix(scores)
            per_corpus[corpus] = corpus_metrics(mats[corpus], idx[corpus])
        if missing:
            unranked[spec.name] = missing
            continue
        out[spec.name] = {
            "macro": report.macro_metrics(mats, idx, list(docs_by_corpus)),
            "real": report.macro_metrics(mats, idx, [c for c in REAL if c in docs_by_corpus]),
            "unseen": report.macro_metrics(mats, idx, [c for c in UNSEEN if c in docs_by_corpus]),
            "noprivy": report.macro_metrics(mats, idx, [c for c in NO_PRIVY if c in docs_by_corpus]),
            "per_corpus": per_corpus,
            "p50": float(np.median(times)) if times else None,
            "p95": float(np.percentile(times, 95)) if times else None,
            "errors": errors,
        }
    # Tied with the leader: the interval of the paired difference contains zero. The leader is
    # picked among the benchmark's own systems, so that adding ours cannot move the mark.
    theirs = [n for n in out if n not in OURS]
    best = max(theirs, key=lambda n: out[n]["macro"][LEADER_METRIC]["value"])
    for name, row in out.items():
        diff = out[best]["macro"][LEADER_METRIC]["_boot"] - row["macro"][LEADER_METRIC]["_boot"]
        row["tied"] = name != best and bool(np.percentile(diff, 2.5) <= 0 <= np.percentile(diff, 97.5))
    return out, unranked


def check_published(rows: dict, published: dict) -> int:
    """Our recomputation of the other systems' per-corpus figures must give the benchmark's own
    committed ones. Returns how many figures were compared."""
    count = 0
    for name, row in rows.items():
        if name in OURS or name not in published:
            continue
        for corpus, metrics in row["per_corpus"].items():
            for key, metric in metrics.items():
                theirs = published[name]["per_corpus"][corpus][key]["value"]
                ours = metric["value"]
                if not (math.isnan(ours) and math.isnan(theirs)) and abs(ours - theirs) > 1e-9:
                    raise ValueError(f"{name}/{corpus}/{key}: {ours} here, {theirs} published")
                count += 1
    return count


def pct(value: float) -> str:
    return report.pct(value)


def interval(metric: dict) -> str:
    return f"{pct(metric['value'])} [{report.pct(metric['lo'], 0)}, {report.pct(metric['hi'], 0)}]"


def ranking(rows: dict) -> list[str]:
    return sorted(rows, key=lambda n: -rows[n]["macro"][LEADER_METRIC]["value"])


def place(rows: dict, name: str, key: str, metric: str) -> str:
    """Where `name` stands among the benchmark's own systems on one figure."""
    value = rows[name][key][metric]["value"]
    others = [r[key][metric]["value"] for n, r in rows.items() if n not in OURS]
    return f"{1 + sum(v > value for v in others)} of {len(others) + 1}"


def system_table(rows: dict, published: dict | None) -> list[str]:
    """With `published`, the all-systems table: it also has the figures without Privy and the
    benchmark's own headline."""
    head = ["#", "System", "Kind", "Direct identifiers fully masked", "Real text (TAB, MAPA)",
            "Without TAB, Nemotron and Gretel EN", "Char recall", "Precision", "F2", "Latency p50"]
    if published is not None:
        head += ["Without Privy", "Precision without Privy", "Official, 8 corpora"]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    rank = 0
    for name in ranking(rows):
        row, ours = rows[name], name in OURS
        rank += not ours
        macro = row["macro"]
        title = BY_NAME[name].title + (" =" if row["tied"] else "")
        cells = ["-" if ours else str(rank), f"**{title}**" if ours else title,
                 report.KIND[BY_NAME[name].kind], interval(macro[LEADER_METRIC]),
                 pct(row["real"][LEADER_METRIC]["value"]), pct(row["unseen"][LEADER_METRIC]["value"]),
                 pct(macro["char_recall"]["value"]), pct(macro["precision"]["value"]), pct(macro["f2"]["value"]),
                 report.ms(row["p50"]) + (" (here)" if ours else "")]
        if published is not None:
            official = published.get(name)
            cells += [pct(row["noprivy"][LEADER_METRIC]["value"]),
                      pct(row["noprivy"]["precision"]["value"])]
            cells.append("not run" if ours or official is None
                         else pct(official["macro"][LEADER_METRIC]["value"]))
        lines.append("| " + " | ".join(cells) + " |")
    return lines


def noprivy_table(rows: dict) -> list[str]:
    """Every system by its direct identifiers fully masked over the corpora without Privy."""
    head = ["#", "System", "Kind", "Direct identifiers fully masked without Privy",
            "Precision without Privy"]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    rank = 0
    for name in sorted(rows, key=lambda n: -rows[n]["noprivy"][LEADER_METRIC]["value"]):
        row, ours = rows[name]["noprivy"], name in OURS
        rank += not ours
        title = BY_NAME[name].title
        cells = ["-" if ours else str(rank), f"**{title}**" if ours else title,
                 report.KIND[BY_NAME[name].kind], pct(row[LEADER_METRIC]["value"]),
                 pct(row["precision"]["value"])]
        lines.append("| " + " | ".join(cells) + " |")
    return lines


def per_corpus_table(name: str, row: dict, docs: dict) -> list[str]:
    head = ["Corpus", "Documents", "English", "Direct spans", "Direct identifiers fully masked",
            "Char recall", "Precision", "F2", "Quasi fully masked"]
    lines = [f"### {BY_NAME[name].title}", "", "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for corpus in SEVEN:
        m = row["per_corpus"][corpus]
        direct = sum(s.kind == "direct" for d in docs[corpus] for s in d.spans)
        mark = " †" if corpus in TRAINED else ""
        lines.append(
            f"| {corpus}{mark} | {len(docs[corpus])} | {sum(d.lang == 'en' for d in docs[corpus])} | {direct} | "
            f"{interval(m[LEADER_METRIC])} | {pct(m['char_recall']['value'])} | {pct(m['precision']['value'])} | "
            f"{pct(m['f2']['value'])} | {pct(m['protected_quasi']['value'])} |")
    return lines + [""]


def summary_lines(rows: dict, english: dict) -> list[str]:
    row = rows[MAIN]["noprivy"]
    lines = [
        f"- The six corpora inside the font's scope (all but Privy, which is developer formats): the "
        f"font fully masks {interval(row[LEADER_METRIC])} of direct identifiers "
        f"(place {place(rows, MAIN, 'noprivy', LEADER_METRIC)}), with precision "
        f"{pct(row['precision']['value'])} (place {place(rows, MAIN, 'noprivy', 'precision')})."]
    for label, table in (("All seven corpora, with Privy included", rows), ("English documents only", english)):
        row = table[MAIN]
        lines.append(
            f"- {label}: the font fully masks {interval(row['macro'][LEADER_METRIC])} of direct identifiers "
            f"(place {place(table, MAIN, 'macro', LEADER_METRIC)}), with precision "
            f"{pct(row['macro']['precision']['value'])} (place {place(table, MAIN, 'macro', 'precision')}) "
            f"and F2 {pct(row['macro']['f2']['value'])} (place {place(table, MAIN, 'macro', 'f2')}).")
    return lines


def main() -> None:
    docs = {c: read_jsonl(CORPORA / f"{c}.jsonl") for c in SEVEN}
    english_docs = {c: kept for c, d in docs.items() if (kept := [x for x in d if x.lang == "en"])}
    published = json.loads((BENCH / "results" / "summary.json").read_text())["text"]
    rows, unranked = score(docs)
    english, _ = score(english_docs)
    if MAIN not in rows:
        raise SystemExit(f"no complete run of {MAIN}: {unranked}")
    checked = check_published(rows, published)

    info = json.loads((report.RUNS / MAIN / "info.json").read_text())
    machine, project, font = info["machine"], info["project"], info["font"]
    commit = (BENCH / ".commit").read_text().strip()
    theirs = sum(n not in OURS for n in rows)
    ours = [n for n in OURS if n in rows]
    dirty = ", with uncommitted changes" if project["uncommitted_changes"] else ""
    skipped = {n: k for n, k in unranked.items() if n in OURS}

    lines = [
        "# The font in an outside benchmark (privaite-bench)",
        "",
        "Written by `bench/privaite/compare.py`; run `bench/privaite/run.sh` to remake it.",
        "",
        "## In short",
        "",
        *summary_lines(rows, english),
        "",
        "These figures are not the benchmark's official leaderboard. Read the limits below first.",
        "",
        "## Limits",
        "",
        ("- The official leaderboard is over **eight** corpora; this comparison is over **seven**. PIILO "
        "(student essays, real text) is left out: it can only be downloaded from Kaggle with a personal "
        "login. Every system here is rescored over the same seven, so the order can differ from the "
        "official one."),
        ("- This project's name model was trained on the training parts of TAB (since 2026-12-26), "
        "Nemotron-PII and Gretel EN, three of the seven corpora (the benchmark uses their test parts). "
        "Its makers also read its scores on test parts of all three while choosing between versions "
        "(see `docs/BENCHMARK.md`), so those three are not unseen data for this project. The column "
        "\"Without TAB, Nemotron and Gretel EN\" leaves them out. Some other systems also trained on some of these corpora; the benchmark's "
        "`METHODOLOGY.md` lists them."),
        ("- The font is made for English and US/Canada formats. It ignores the document language, and "
        "four of the corpora have documents in other languages."),
        ("- Privy is developer formats (JSON, SQL, HTML and the like). The font is made for business and "
        "legal documents, so this corpus is outside its scope (`docs/BENCHMARK.md`). That was decided on "
        "2026-12-25, after these figures were known, so every figure over seven corpora stays, and the "
        "ones without Privy are given beside them."),
        ("- The benchmark is maintained by the author of PrivAiTe, one of the systems in it (its readme "
        "says so)."),
        ("- Latency was measured only for this project's systems, on this machine "
        f"({machine['cpu']}, {machine['memory_gb']} GB, load average "
        f"{info['load_average_at_start'][0]} at the start) while other work was running, so it is "
        "indicative only. Every other latency comes from the benchmark's own machine (its readme says "
        "Apple M1 Pro) and is not comparable. The font's time includes starting one `hb-shape` process "
        "per document, which an application that draws the font does not do."),
        "",
        "## What was run",
        "",
        f"- Benchmark: privaite-bench at commit `{commit}`, unpacked in `data/external/privaite-bench/`.",
        (f"- Corpora ({len(SEVEN)}): {', '.join(SEVEN)}; downloaded and selected by the benchmark's own "
        "`pbench.sources`, which checks every file against a pinned sha256."),
        ("- Suite: text only. The structured (agent request) suite needs a request-level integration, "
        "which a font does not have."),
        f"- Font: `{font['file']}`, {font['size_bytes']:,} bytes, sha256 `{font['sha256']}`.",
        f"- Project: commit `{project['commit']}`{dirty}. {info['versions']['harfbuzz']}.",
        ("- Listed as kind \"library\": the benchmark's choices are request integration, text library and "
        "standalone model, and the font is a packaged detector (rules and a small name model), neither "
        "a request integration nor a bare model."),
        (f"- The benchmark lists {sum(n not in OURS for n in BY_NAME)} systems; {theirs} are scored on text and "
        "are compared here. The others work only on whole requests."),
        (f"- The other {theirs} systems were not run here: their figures are recomputed from the outcomes "
        "the benchmark stores for them."),
        (f"- Check on this script: {checked:,} per-corpus figures of those {theirs} systems, recomputed here, "
        "are equal to the ones in the benchmark's committed `results/summary.json`."),
        "- Errors on this project's systems: " + ", ".join(f"{BY_NAME[n].title} {rows[n]['errors']}" for n in ours)
        + " documents." + (f" Not complete, so not shown: {skipped}." if skipped else ""),
        "",
        "## All systems, without Privy",
        "",
        ("Macro average over the six corpora inside the font's scope, ordered by the direct identifiers "
        "fully masked. `#` numbers the benchmark's own systems; this project's rows (in bold) are "
        "placed by value and not numbered."),
        "",
        *noprivy_table(rows),
        "",
        "## All systems, seven corpora",
        "",
        ("Macro average: every corpus weighs the same. Brackets are the 95% interval (the benchmark's "
        "document bootstrap). `#` numbers the benchmark's own systems; this project's rows (in bold) are "
        "placed by value and not numbered. `=` marks a system statistically tied with #1. The last column "
        "is the benchmark's published headline over its eight corpora."),
        "",
        *system_table(rows, published),
        "",
        "## All systems, English documents only",
        "",
        "Only documents marked English: "
        + ", ".join(f"{c} {len(d)}" for c, d in english_docs.items())
        + f" ({sum(map(len, english_docs.values())):,} of {sum(map(len, docs.values())):,} documents). "
        "Macro average over the same seven corpora.",
        "",
        *system_table(english, None),
        "",
        "## This project, per corpus",
        "",
        "† the name model saw the training part of this corpus.",
        "",
        *[line for n in ours for line in per_corpus_table(n, rows[n], docs)],
        "## How to rerun",
        "",
        "```sh",
        "bench/privaite/run.sh",
        "```",
        "",
        ("It installs the two systems into the unpacked benchmark, builds the harness environment and "
        "downloads the corpora only if they are missing, throws away the earlier outcomes of this "
        "project's systems (so a rebuilt font is scored afresh), runs them, and writes this file. It "
        "needs `uv`, `hb-shape` and the project's `.venv`. See `bench/privaite/README.md`."),
        "",
    ]
    OUT.write_text("\n".join(lines))
    print(f"wrote {OUT}; {checked} published figures matched")


if __name__ == "__main__":
    main()
