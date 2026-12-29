"""The second opinion's marks on contracts of CUAD, for bench/second_opinion.py.

    PYTHONPATH=src:. .venv-bench/bin/python -m bench.make.second_opinion read
    PYTHONPATH=src:. .venv-bench/bin/python -m bench.make.second_opinion held-out

Runs the NVIDIA GLiNER PII model (data/models/nvidia-gliner-pii, as the benchmark's detector
gliner-nvidia) with every label of its card and writes build/second-opinion/<part>/gl.jsonl: per
contract its finds as [start, end, label, score]. No text of a contract is written. A contract is
appended as soon as it is done, so a stopped run goes on where it was.

`read` is 90 contracts of CUAD's training part (seed 1); `held-out` is every contract of its
development fifth; `rest` is the training part without the 90 of `read` (318 contracts), whose
marks may be used in training.
"""
import argparse
import json
import random
import time
from pathlib import Path

from bench import kinds, sets
from bench.detectors import gliner
from train import legal

OUT = sets.ROOT / "build" / "second-opinion"
READ, SEED = 90, 1


def contracts(part: str) -> list[tuple[str, str]]:
    """(id, text) of the part's contracts; the ids are those bench/second_opinion.py looks up."""
    if part == "held-out":
        return [(f"cuaddev:{i}", text) for i, (_, text) in enumerate(legal.cuad_contracts(dev=True))]
    texts = legal.cuad_contracts(dev=False)
    order = list(range(len(texts)))
    random.Random(SEED).shuffle(order)
    picked = order[:READ] if part == "read" else sorted(order[READ:])
    return [(f"cuad:{i}", texts[i][1]) for i in picked]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("part", choices=("read", "held-out", "rest"))
    parser.add_argument("--limit", type=int, help="only so many contracts (to try the set-up)")
    parser.add_argument("--out", help="another file than build/second-opinion/<part>/gl.jsonl")
    args = parser.parse_args()
    path = Path(args.out) if args.out else OUT / args.part / "gl.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if path.exists():
        done = {json.loads(line)["id"] for line in path.read_text(encoding="utf-8").splitlines() if line}
    model = gliner.Gliner("second", gliner._NVIDIA, list(kinds.NEMOTRON), gliner._NVIDIA_NAMES)
    model.load()
    start, words = time.time(), 0
    with open(path, "a", encoding="utf-8") as handle:
        for ident, text in contracts(args.part)[: args.limit]:
            if ident in done:
                continue
            cut = sorted(gliner.pieces(text, model.limit, model.split), key=lambda piece: len(piece[1]))
            found = model._run([piece for _, piece in cut])
            spans = sorted((offset + s["start"], offset + s["end"], s["label"], round(float(s["score"]), 3))
                           for (offset, _), result in zip(cut, found) for s in result)
            handle.write(json.dumps({"id": ident, "spans": spans}) + "\n")
            handle.flush()
            words += len(text.split())
            print(f"{ident} {len(spans)} finds; {words} words, {words / (time.time() - start):.0f} words/s", flush=True)


if __name__ == "__main__":
    main()
