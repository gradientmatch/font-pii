"""Writes the set `formats-canpii` from canpii's own corpus generator, with its defaults.

    .venv-bench/bin/python -m bench.make.canpii_corpus

canpii is used from its source folder; importing it needs Presidio, hence that environment.
Only the English sentences are kept.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "data" / "external" / "canpii" / "src"
OUT = ROOT / "data" / "canpii-corpus" / "corpus.jsonl"
PER_TEMPLATE = 10
SEED = 2026


def rows(corpus) -> list[dict]:
    """One row for every English sentence: its text, spans, template kind and context word."""
    english = [e for e in corpus if e.language == "en"]
    return [{"id": f"canpii-{number}", "text": e.text, "kind": e.kind,
             "has_context": e.has_context,
             "spans": [{"entity": s.entity, "start": s.start, "end": s.end} for s in e.spans]}
            for number, e in enumerate(english)]


def main() -> None:
    sys.path.insert(0, str(SOURCE))
    from canpii.synthetic import build_corpus

    made = rows(build_corpus(n_per_template=PER_TEMPLATE, seed=SEED))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in made),
                   encoding="utf-8")
    print(f"{OUT}: {len(made)} sentences")


if __name__ == "__main__":
    main()
