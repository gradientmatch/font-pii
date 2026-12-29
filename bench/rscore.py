"""RedactionBench's own measure, R-Score, of the saved predictions, written to
docs/REDACTIONBENCH.md.

    PYTHONPATH=src:. .venv/bin/python -m bench.rscore

The scores come from the data set's official scorer, run as a process of its own.
"""
import json
import re
import subprocess
import sys

from bench import run, seen, sets

SET = "docs-redactionbench"
DATA = sets.ROOT / "data" / "redactionbench"
OUT = run.OUT / "rscore"
PAGE = sets.ROOT / "docs" / "REDACTIONBENCH.md"
FONT = "pii-font"  # the font as drawn
# The beginnings of our detectors' names and the leaderboard's word for what each is.
_TYPES = (("pii-font-reference", "Library"), ("pii-font", "Font"), ("cloaked", "Font"),
          ("presidio", "Library"), ("gliner", "Span-level"), ("tracer", "Token-level"),
          ("cobuildx", "Token-level"), ("privacy-filter", "Token-level"))
# The beginning of our detectors' names and the leaderboard's name of the same maker's model.
_PAIRS = (("gliner-nvidia", "NVIDIA GLiNER PII"), ("gliner-pii-small", "Knowledgator GLiNER PII"),
          ("tracer", "Perplexity PII-Tracer"), ("cobuildx-17m", "CobuildX 17M"),
          ("cobuildx-32m", "CobuildX 32M"), ("cobuildx-68m", "CobuildX 68M"),
          ("privacy-filter", "OpenAI Privacy Filter"), ("gliner2-fastino", "Fastino GLiNER2 PII"),
          ("gliner-gretel", "Gretel GLiNER bi-large"))
# Of those, the detector models placed near the top of the leaderboard, named in "In short".
_DETECTOR_MODELS = tuple(start for start, _ in _PAIRS[2:])
_AGENT = "General-purpose agent"  # the leaderboard's word for a language model told to redact
_COUNTS = ("one", "two", "three", "four", "five", "six", "seven")
# What a tool is called in "In short"; a tool that is not here keeps the name of its rows.
_NAMES = {"pii-font": "the font", "gliner-nvidia": "NVIDIA's GLiNER model",
          "gliner-pii-small": "the small GLiNER model", "cloaked-sans-pii": "Cloaked Sans PII",
          "presidio": "Presidio", "tracer": "Perplexity's PII-Tracer",
          "cobuildx-17m": "CobuildX's 17M model", "cobuildx-32m": "CobuildX's 32M model",
          "cobuildx-68m": "CobuildX's 68M model", "privacy-filter": "OpenAI's Privacy Filter",
          "gliner2-fastino": "Fastino's GLiNER2 model", "gliner-gretel": "Gretel's GLiNER model"}
_SUFFIX = re.compile(r"-core|@|-reference")
_PLAIN_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")


def write_predictions(path, docs, saved: dict) -> None:
    """The scorer's predictions file from a saved prediction of the harness."""
    if saved.get("texts_sha256") != run.digest(doc.text for doc in docs):
        raise ValueError(f"{path.stem}: the saved predictions are of other texts; predict again")
    lines = [{"document_id": doc.id,
              "predictions": [{"start": r[0], "end": r[1]} for r in ranges if r[1] > r[0]]}
             for doc, ranges in zip(docs, saved["ranges"], strict=True)]
    path.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")


def leaderboard(readme: str) -> list[tuple[int, str, str, float]]:
    """(rank, model, type, R-Score) of the table under "### Leaderboard"."""
    error = ValueError("the leaderboard table of the data set's README cannot be read")
    found = re.search(r"^### Leaderboard.*?$(.*?)(?=^#|\Z)", readme, re.M | re.S)
    lines = [line for line in (found[1].splitlines() if found else []) if line.startswith("|")]
    cells = [[cell.strip() for cell in line.strip().strip("|").split("|")] for line in lines]
    if len(cells) < 3 or cells[0][:2] != ["Rank", "Model"] or "R-Score" not in cells[0][-1]:
        raise error
    rows = []
    for row in cells[2:]:
        try:
            rank, model, family, score = row
            name = _PLAIN_LINK.sub(r"\1", model).replace("†", "").strip()
            rows.append((int(rank), name, family, float(score)))
        except ValueError:
            raise error from None
    return rows


def place(board, score: float) -> int:
    """The leaderboard place a score would take: the models above it, plus one."""
    return 1 + sum(other > score for _, _, _, other in board)


def merged(board, ours) -> list[tuple[int, str, str, float, bool]]:
    """(place, model, type, R-Score, run here) by score; of equal scores the leaderboard's row
    comes first. `ours` holds (name, type, score)."""
    rows = [(rank, name, family, score, False) for rank, name, family, score in board]
    rows += [(place(board, score), name, family, score, True) for name, family, score in ours]
    return sorted(rows, key=lambda row: (-row[3], row[4]))


def tool(detector: str) -> str:
    """The tool of a row: its name up to the first `-core`, `@` or `-reference`, with
    `presidio-canpii` counted as Presidio."""
    name = _SUFFIX.split(detector, maxsplit=1)[0]
    return "presidio" if name == "presidio-canpii" else name


def tool_place(results: dict) -> tuple[int, list[tuple[str, float]]]:
    """The drawn font's place among the tools run here on the business documents, and
    (tool, figure) by figure. Every other tool counts once, by its best row; the font by the
    row as drawn."""
    font = results[FONT]["business"]
    best: dict[str, float] = {}
    for detector, found in results.items():
        name = tool(detector)
        best[name] = max(best.get(name, 0.0), found["business"])
    best[tool(FONT)] = font
    ordered = sorted(best.items(), key=lambda item: -item[1])
    return 1 + sum(score > font for _, score in ordered), ordered


def _ranges(ranks) -> str:
    """"1 to 5 and 11" for 1, 2, 3, 4, 5, 11."""
    runs: list[list[int]] = []
    for rank in sorted(ranks):
        if runs and rank == runs[-1][1] + 1:
            runs[-1][1] = rank
        else:
            runs.append([rank, rank])
    said = [str(a) if a == b else f"{a} to {b}" for a, b in runs]
    return said[0] if len(said) == 1 else f"{', '.join(said[:-1])} and {said[-1]}"


def detector_models(board, results) -> tuple[str, str]:
    """What "In short" says of the leaderboard's detector models that were run: the words after
    "the tools run here on those documents", and a sentence on the models that were not run,
    down to the lowest of those places. Both empty when none was run."""
    names = {model for start, model in _PAIRS if start in _DETECTOR_MODELS and start in results}
    ran = [rank for rank, model, _, _ in board if model in names]
    if not ran:
        return "", ""
    among = (f", including the {_COUNTS[len(ran) - 1]} detector model{'s' * (len(ran) > 1)} "
             f"placed {_ranges(ran)} on the leaderboard")
    every = {model for start, model in _PAIRS if start in results}
    above = [row for row in board if row[0] <= max(ran) and row[1] not in every]
    agents = [rank for rank, _, family, _ in above if family == _AGENT]
    others = [model for _, model, family, _ in above if family != _AGENT]
    said = []
    if agents:
        said.append(f"the general-purpose language-model agents (places {_ranges(agents)}), "
                    "which cannot be run here")
    if others:
        said.append(", ".join(others))
    if not said:
        return among, ""
    return among, (f" Of the leaderboard's models down to place {max(ran)}, those not run are "
                   f"{', and '.join(said)}.")


def _published_table(board, results: dict) -> str:
    """Each model run here that the leaderboard has too: the row with all labels, over all
    documents, beside the published figure, by the published place."""
    from bench.report import table

    published = {model: (rank, score) for rank, model, _, score in board}
    rows = []
    for start, model in _PAIRS:
        if start in results and model in published:
            rank, theirs = published[model]
            ours = round(results[start]["mean_rscore"], 3)
            rows.append((rank, [model, start, f"{ours:.3f}", f"{theirs:.3f}",
                                f"{ours - theirs:+.3f}"]))
    return table(["model", "our row", "run here", "published", "difference"],
                 [row for _, row in sorted(rows, key=lambda item: item[0])])


def _why_they_differ(board, results: dict) -> list[str]:
    """What is known of the two differences that are not small, as far as both rows were run."""
    published = {model: score for _, model, _, score in board}
    gretel, small = "gliner-gretel", "gliner-pii-small"
    model = dict(_PAIRS)[gretel]
    if gretel not in results or small not in results or model not in published:
        return []
    lower = published[model] - round(results[gretel]["mean_rscore"], 3)
    if lower <= 0:
        return []
    return [f"Gretel's model scores {lower:.3f} lower here than published and the cause was not "
            "found (a threshold tuned on the benchmark is possible); the small GLiNER row differs "
            "because the leaderboard ran the base model."]


def categories(path) -> dict[str, str]:
    """{document id: category} from the data set's metadata; nothing else is kept."""
    with open(path, encoding="utf-8") as handle:
        rows = (json.loads(line) for line in handle if line.strip())
        return {row["document_id"]: row["source_metadata"]["category"] for row in rows}


def part_means(output: dict, of: dict[str, str]) -> dict[str, float]:
    """The mean R-Score over the business documents and over the technical ones."""
    scores = {"business": [], "technical": []}
    for row in output["document_scores"]:
        category = of[row["document_id"]]
        business = category in sets.REDACTIONBENCH_BUSINESS
        if not business and category not in sets.REDACTIONBENCH_TECH:
            raise ValueError(f"the category {category!r} is in neither part of the set")
        scores["business" if business else "technical"].append(row["rscore"])
    return {part: sum(found) / len(found) for part, found in scores.items()}


def _type(detector: str) -> str:
    return next((word for start, word in _TYPES if detector.startswith(start)), "not said")


def _score(detector: str, docs, saved_path) -> dict:
    """The scorer's output for one detector's saved predictions."""
    predictions = OUT / f"{detector}.ndjson"
    write_predictions(predictions, docs, json.loads(saved_path.read_text(encoding="utf-8")))
    output = OUT / f"{detector}.scores.json"
    subprocess.run([sys.executable, "-B", str(DATA / "score.py"), "--dataset",
                    str(DATA / "documents.ndjson"), "--predictions", str(predictions),
                    "--output", str(output)], check=True)
    return json.loads(output.read_text(encoding="utf-8"))


def _revision() -> str:
    path = DATA / ".revision"
    if path.is_file():
        return f"`{path.read_text(encoding='utf-8').strip()}`"
    return "see data/SHA256SUMS"


def _pairs(detectors) -> str:
    """The tools with a row both here and on the leaderboard, as far as they were run."""
    said = []
    for start, model in _PAIRS:
        here = "rows" if any(d.startswith(start) for d in detectors) else "rows (not run yet)"
        said.append(f"our `{start}*` {here} and \"{model}\"")
    return "; ".join(said)


def _higher_on_business(results: dict) -> list[str]:
    """The limit on reading the business figures against the leaderboard, as long as it holds."""
    gains = {d: r["business"] - r["mean_rscore"] for d, r in results.items()}
    if min(gains.values()) <= 0:
        return []
    return ["Every tool run here scores higher on the business documents than on all documents "
            f"(by {min(gains.values()):.2f} to {max(gains.values()):.2f}; the font by "
            f"{gains[FONT]:.2f}), so the font's place among the leaderboard's models would "
            "probably not rise if those models were scored on business documents alone."]


def _limits(results: dict) -> list[str]:
    detectors = list(results)
    return [
        "These are our own runs of the official scorer, not leaderboard entries.",
        "The leaderboard tunes each model's threshold on the benchmark itself; ours are run as "
        "they are.",
        "Tools we ran ourselves may differ in settings from the same model on the leaderboard. "
        f"The pairs on both sides: {_pairs(detectors)}. The leaderboard's Knowledgator row links "
        "the base model, ours is the small one. The settings are not the same: our label lists "
        "and thresholds are in [BENCHMARK.md](BENCHMARK.md), section 6.",
        seen.note(SET, detectors),
        *_higher_on_business(results),
    ]


def _business_table(results: dict, business: int, technical: int) -> str:
    """Every row run here by its R-Score on the business documents."""
    from bench.report import table

    rows = []
    for detector, r in sorted(results.items(), key=lambda item: -item[1]["business"]):
        where = 1 + sum(other["business"] > r["business"] for other in results.values())
        rows.append([where, detector, _type(detector), f"{r['business']:.3f}",
                     f"{r['mean_rscore']:.3f}", f"{r['technical']:.3f}"])
    return table(["place", "detector", "type", f"business R-Score ({business})",
                  f"all documents ({business + technical})", f"technical ({technical})"],
                 [[str(cell) for cell in row] for row in rows])


def page(board, results: dict, of: dict[str, str]) -> str:
    """The results page; `results` maps each detector to the scorer's output and part means,
    `of` each document to its category."""
    from bench.report import table

    font = results[FONT]["mean_rscore"]
    names = sorted({c for r in results.values() for c in r["per_category"]})
    business = sum(c in sets.REDACTIONBENCH_BUSINESS for c in of.values())
    technical = sum(c in sets.REDACTIONBENCH_TECH for c in of.values())
    ours = [(d, _type(d), r["mean_rscore"]) for d, r in results.items()]
    runs = [[d, f"{r['mean_rscore']:.3f}", f"{r['business']:.3f}", f"{r['technical']:.3f}",
             *[f"{r['per_category'][c]:.2f}" for c in names]] for d, r in results.items()]
    among, tools = tool_place(results)
    listed = ", ".join(f"{_NAMES.get(name, name)} {score:.3f}" for name, score in tools)
    including, not_run = detector_models(board, results)
    published = []
    if any(start in results and model in {row[1] for row in board} for start, model in _PAIRS):
        published = [
            "## Run here and as published",
            "Our runs use each model's published settings and are not the leaderboard's tuned "
            "runs: the leaderboard tunes each model's threshold on the benchmark itself. Both "
            f"figures are mean R-Scores over all {business + technical} documents; ours is of "
            "the row with all labels, and the difference is ours less the published one. The "
            "leaderboard's Knowledgator row is of the base model, ours of the small one.",
            _published_table(board, results),
            *_why_they_differ(board, results)]
    of_business = ", ".join(sets.REDACTIONBENCH_BUSINESS)
    of_technical = ", ".join(sets.REDACTIONBENCH_TECH)
    every = []
    for where, name, family, score, here in merged(board, ours):
        cells = [where, name, family, f"{score:.3f}", "run here" if here else "leaderboard"]
        every.append([f"**{c}**" for c in cells] if here else cells)
    versions = ", ".join(sorted({r["score_version"] for r in results.values()}))
    documents = ", ".join(sorted({str(r["documents"]) for r in results.values()}))
    invalid = sum(r["invalid_documents"] for r in results.values())
    return "\n\n".join([
        "# The font on RedactionBench's own measure (R-Score)",
        "Written by `bench/rscore.py`.",
        "## In short",
        f"- On the {business} business documents, the part of the set inside the font's scope, "
        f"the drawn font (`{FONT}`) has an R-Score of {results[FONT]['business']:.3f}: place "
        f"{among} of {len(tools)} among the tools run here on those documents{including} "
        f"({listed}).{not_run} The "
        f"leaderboard publishes one figure per model over all {business + technical} documents, "
        "so no place among its models can be given for the business documents.\n"
        f"- Over all {business + technical} documents, which include the {technical} technical "
        f"ones that are outside the font's scope, its R-Score is {font:.3f}: it would take place "
        f"{place(board, font)} among the {len(board)} models of the data set's leaderboard.",
        "These figures are not leaderboard entries. Read the limits below first.",
        "## Limits",
        "\n".join(f"- {line}" for line in _limits(results)),
        "## Business documents only",
        "Every row run here, ordered by its mean R-Score over the business documents "
        f"({of_business}). The place is among the rows run here. Beside it are the means over all "
        f"documents and over the technical ones ({of_technical}).\n\n"
        "For the place among tools in \"In short\", each tool counts once, by its best row, and "
        "the font by the row as drawn. A row's tool is its name up to the first `-core`, `@` or "
        "`-reference` suffix, with `presidio-canpii` counted as Presidio and each model as a "
        "tool of its own.",
        _business_table(results, business, technical),
        "## Our runs",
        "The mean R-Score over all documents, over the business documents "
        f"({of_business}) and over the technical ones "
        f"({of_technical}), then over the documents of each category.",
        table(["detector", "R-Score", f"business ({business})", f"technical ({technical})",
               *names], runs),
        "## With the leaderboard",
        "A leaderboard row has its published rank. A row run here (in bold) has the place it "
        "would take among the leaderboard's models; the other rows run here are not counted.",
        table(["place", "model", "type", "R-Score", "source"], every),
        *published,
        "## What was run",
        "\n".join([
            f"- Data set: RedactionBench, test; revision: {_revision()}.",
            f"- Scorer: the data set's `score.py`, score version `{versions}`.",
            f"- Documents: {documents}; invalid documents over all runs: {invalid}.",
            "- Predictions: the ones the benchmark saved (`build/bench/pred/`).",
            "- To rerun: `PYTHONPATH=src:. .venv/bin/python -m bench.rscore`",
        ]),
    ]) + "\n"


def main() -> None:
    from bench.detectors import DETECTORS

    board = leaderboard((DATA / "README.md").read_text(encoding="utf-8"))
    docs = sets.load(SET)
    of = categories(DATA / "documents.ndjson")
    OUT.mkdir(parents=True, exist_ok=True)
    results = {}
    for detector in DETECTORS:
        saved = run.OUT / "pred" / detector / f"{SET}.json"
        if saved.is_file():
            output = _score(detector, docs, saved)
            results[detector] = {**output, **part_means(output, of)}
    if FONT not in results:
        sys.exit(f"no saved predictions of {FONT} on {SET}")
    PAGE.write_text(page(board, results, of), encoding="utf-8")
    print(PAGE)


if __name__ == "__main__":
    main()
