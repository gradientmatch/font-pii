"""Command line of the benchmark.

    python -m bench.run predict --detector NAME --set ID [--limit N]
    python -m bench.run score   [--detector NAME] [--set ID]
    python -m bench.run report  [--out docs/BENCHMARK-RESULTS.md]
    python -m bench.run list
"""
import argparse
import hashlib
import json
import platform
import subprocess
import sys
import time
from pathlib import Path

from bench import report, sets
from bench.detectors import DETECTORS, make
from bench.score import score_set

OUT = sets.ROOT / "build" / "bench"


def machine() -> str:
    """The processor and system the speeds were measured on."""
    try:
        chip = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True,
                              text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        chip = platform.processor() or platform.machine()
    return f"{chip}, {platform.system()} {platform.release()}, Python {platform.python_version()}"


def digest(texts) -> str:
    """A fingerprint of the texts of a set, so old predictions are never scored on new texts."""
    return hashlib.sha256("\x00".join(texts).encode("utf-8")).hexdigest()


def _write(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def predict(detector_name: str, set_id: str, limit: int | None = None) -> Path:
    """Saves what a detector hides on a set; with `limit`, on its first documents only, in a
    file of its own marked partial. A part of a set is not predicted but cut from its parent."""
    part = sets.SETS.get(set_id)
    if part and part.part_of:
        if limit:
            raise ValueError(f"{set_id} is cut from {part.part_of}; it takes no --limit")
        return cut(detector_name, set_id)
    detector = make(detector_name)
    texts = [doc.text for doc in sets.load(set_id)][:limit]
    if hasattr(detector, "load"):
        detector.load()
    began = time.perf_counter()
    ranges = detector.predict(texts)
    seconds = time.perf_counter() - began - getattr(detector, "overhead_seconds", 0.0)
    partial = {"partial": True} if limit else {}
    path = OUT / "pred" / detector_name / f"{set_id}{'.partial' if limit else ''}.json"
    _write(path, {
        "detector_name": detector_name, "detector": detector.describe(), "set": set_id,
        **partial, "documents": len(texts), "texts_sha256": digest(texts), "seconds": seconds,
        "machine": machine(),
        "words": sum(len(text.split()) for text in texts), "ranges": ranges,
    })
    return path


def cut(detector_name: str, set_id: str) -> Path:
    """Saves the predictions of a part of a set, taken out of the saved ones of its parent."""
    parent = sets.SETS[set_id].part_of
    source = OUT / "pred" / detector_name / f"{parent}.json"
    if not source.is_file():
        raise sets.MissingData(f"{source} is not there; predict {detector_name} on {parent} first")
    saved = json.loads(source.read_text(encoding="utf-8"))
    whole = sets.load(parent)
    if (saved["documents"] != len(whole) or len(saved["ranges"]) != len(whole)
            or saved.get("texts_sha256") != digest(doc.text for doc in whole)):
        raise ValueError(f"{source}: the texts of {parent} have changed; predict again")
    places = sets.places(set_id, whole)
    texts = [whole[i].text for i in places]
    path = source.with_name(f"{set_id}.json")
    _write(path, {
        **saved, "set": set_id, "documents": len(places), "texts_sha256": digest(texts),
        "seconds": None, "words": sum(len(text.split()) for text in texts),
        "ranges": [saved["ranges"][i] for i in places], "cut_from": parent,
        "note": f"cut from the saved predictions of {parent}; time not measured",
    })
    return path


def renew(detector: str | None = None, set_id: str | None = None) -> int:
    """Makes or renews the cut of every part whose parent's saved prediction is newer. Where the
    parent's is out of date, the old cut and its score are removed; returns how many."""
    stale = 0
    for part_id, part in sets.SETS.items():
        if not part.part_of or set_id not in (None, part_id):
            continue
        for source in _files("pred", detector, part.part_of):
            if source.name != f"{part.part_of}.json":  # a partial run is not cut
                continue
            made = source.with_name(f"{part_id}.json")
            if made.is_file() and made.stat().st_mtime >= source.stat().st_mtime:
                continue
            try:
                cut(source.parent.name, part_id)
            except ValueError as error:
                stale += 1
                print(f"skipped: {error}", file=sys.stderr)
                made.unlink(missing_ok=True)
                (OUT / "scores" / source.parent.name / made.name).unlink(missing_ok=True)
    return stale


def score(path: Path) -> Path:
    """Scores one prediction file."""
    saved = json.loads(path.read_text(encoding="utf-8"))
    loaded = sets.load(saved["set"])
    docs = loaded[:saved["documents"]] if saved.get("partial") else loaded
    if saved["documents"] != len(docs) or len(saved["ranges"]) != len(docs):
        raise ValueError(f"{path}: {saved['documents']} documents, the set has {len(docs)}")
    if saved.get("texts_sha256") != digest(doc.text for doc in docs):
        raise ValueError(f"{path}: the texts of {saved['set']} have changed; predict again")
    result = {k: v for k, v in saved.items() if k != "ranges"}
    result["notes"] = loaded.notes
    result["scores"] = score_set(docs, saved["ranges"], sets.SETS[saved["set"]].names_only)
    out = OUT / "scores" / saved["detector_name"] / path.name
    _write(out, result)
    return out


def _files(kind: str, detector: str | None = None, set_id: str | None = None) -> list[Path]:
    names = [f"{set_id}.json", f"{set_id}.partial.json"] if set_id else ["*.json"]
    return sorted(p for n in names for p in (OUT / kind).glob(f"{detector or '*'}/{n}"))


def listing() -> str:
    """The sets and detectors, and what is missing."""
    lines = ["sets:"]
    for set_id in sets.SETS:
        try:
            state = f"{len(sets.load(set_id))} documents"
        except sets.MissingData as error:
            state = f"missing: {error}"
        lines.append(f"  {set_id:20} {state}")
    lines.append("detectors:")
    for name in DETECTORS:
        try:
            make(name)
            state = "ready"
        except sets.MissingData as error:
            state = f"missing: {error}"
        lines.append(f"  {name:20} {state}")
    return "\n".join(lines)


def _positive(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return number


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(prog="python -m bench.run", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("predict", "score"):
        sub = commands.add_parser(command)
        sub.add_argument("--detector", choices=list(DETECTORS), required=command == "predict")
        sub.add_argument("--set", choices=list(sets.SETS), required=command == "predict")
    commands.choices["predict"].add_argument(
        "--limit", type=_positive, help="only the first N documents, for a smoke test")
    commands.add_parser("report").add_argument(
        "--out", default=str(sets.ROOT / "docs" / "BENCHMARK-RESULTS.md"))
    commands.add_parser("list")
    args = parser.parse_args(argv)
    if args.command == "predict":
        if not sets.SETS[args.set].part_of:
            print(predict(args.detector, args.set, args.limit))
            return
        if args.limit:
            parser.error(f"{args.set} is cut from {sets.SETS[args.set].part_of}; no --limit")
        try:
            print(predict(args.detector, args.set))
        except (sets.MissingData, ValueError) as error:
            parser.exit(1, f"{error}\n")
    elif args.command == "score":
        stale = renew(args.detector, args.set)
        paths = _files("pred", args.detector, args.set)
        if not paths and not stale:
            parser.exit(1, "no predictions to score\n")
        for path in paths:
            try:
                print(score(path))
            except ValueError as error:  # the set changed after the prediction was made
                stale += 1
                print(f"skipped: {error}", file=sys.stderr)
                old = OUT / "scores" / path.parent.name / path.name
                if old.is_file():
                    old.unlink()  # so the report cannot show a score of the old texts
        if stale:
            parser.exit(1, f"{stale} prediction files are out of date; predict again\n")
    elif args.command == "report":
        found = [json.loads(p.read_text(encoding="utf-8")) for p in _files("scores")]
        if all(f.get("partial") for f in found):
            parser.exit(1, "no scores to report\n")
        Path(args.out).write_text(report.render(found), encoding="utf-8")
        print(args.out)
    else:
        print(listing())


if __name__ == "__main__":
    main()
