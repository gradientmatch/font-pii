"""All systems on the development sets and, only with --final, on the test sets.

    PYTHONPATH=src:. .venv/bin/python -m train.evaluate           # development sets
    PYTHONPATH=src:. .venv/bin/python -m train.evaluate --final   # test rows and Canadian set

--final is for the report: it is the only code that reads the test file, and every run is
appended to build/names/final-runs.log so that the number of runs is known.
The tagger is the shipped path: names.Model on the model file, line by line. If build/names/
holds round1/ (its names.py and model file), round2/ or round3/names_model.json, those are
scored too.
"""
import argparse
import importlib.util
import time

import numpy as np
import torch

from pii_font import names
from train import data, neural
from train.canadian_test import generate
from train.learn import spans_from_flags, unseen_in
from train.scoring import HEADER, merge_gold, row, score

TEST_ROWS = 2000
KEPT = data.ROOT / "build" / "names"  # earlier models and the log of final runs


class Baselines:
    """Word list only, and word list plus capital letter. Counts come from the training rows."""

    def __init__(self, corpus, model: names.Model):
        train = corpus["train"]
        word, size = train["word"], len(corpus["vocab"])
        is_word = word >= 0
        named = is_word & ((train["label"] == data.FIRST) | (train["label"] == data.LAST))
        capital = is_word & (train["shape"] != names.LOWER)
        count = lambda mask: np.bincount(word[mask], minlength=size)
        self.stats = {w: s for w, s in zip(corpus["vocab"], zip(count(is_word), count(named), count(capital), count(capital & named))) if s[0]}
        from train.wordlist import Lists

        lists = Lists()
        self.listed = set(model.classes)
        self.in_lists = self.listed & (set(lists.first) | set(lists.last))

    def is_name(self, word: str, capital_only: bool) -> bool:
        if word not in self.listed:
            return False
        stats = self.stats.get(word)
        seen, named = (stats[2], stats[3]) if stats and capital_only else (stats[0], stats[1]) if stats else (0, 0)
        return 2 * named >= seen if seen else word in self.in_lists

    def flags(self, arrays, vocab, capital_only: bool) -> np.ndarray:
        table = np.array([self.is_name(w, capital_only) for w in vocab] + [False])
        flags = table[np.where(arrays["word"] >= 0, arrays["word"], len(vocab))]
        if capital_only:
            flags &= arrays["shape"] != names.LOWER
        return flags.astype(np.uint8)


def round1_model():
    """The first model with the code it was made for, or None."""
    path = KEPT / "round1" / "pii_font" / "names.py"
    if not path.exists():
        return None
    spec = importlib.util.spec_from_file_location("names_round1", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Model.load()


def kept_model(round_name: str):
    path = KEPT / round_name / "names_model.json"
    return names.Model.load(path) if path.exists() else None


def tagger_spans(model, texts, width_of=None):
    out = []
    for i, text in enumerate(texts):
        spans = []
        for offset, line in data.lines(text, width_of(i) if width_of else None):
            spans += [(offset + a, offset + b) for a, b in model.name_spans(line, data.taken_spans(line))]
        out.append(spans)
    return out


def development_sets():
    for part in data.PARTS:
        texts, gold = data.dev_gold(part)
        width = (lambda i: data.width_for(11, i)) if part.endswith("_wrapped") else None
        yield part, texts, gold, width
    for part in data.EXTRA_DEV:
        yield (part, *data.dev_gold(part), None)


def final_sets():
    rows = data.load("test", slice(0, TEST_ROWS))
    texts = [t for t, _ in rows]
    gold = [merge_gold(t, s) for t, s in rows]
    yield "test", texts, gold, None
    width = lambda i: data.width_for(13, i)
    yield "test_wrapped", texts, [data.cut_at_breaks(t, g, width(i)) for i, (t, g) in enumerate(zip(texts, gold))], width
    yield ("canadian_held", *generate("held"), None)


def main(final: bool):
    corpus = data.cache()
    model = names.Model.load()
    baselines = Baselines(corpus, model)
    saved = torch.load(neural.PATH, weights_only=False)
    unseen = unseen_in(corpus)
    first, second, third = round1_model(), kept_model("round2"), kept_model("round3")
    if final:
        with open(KEPT / "final-runs.log", "a") as log:
            log.write(time.strftime("%Y-%m-%d %H:%M:%S") + " final scoring run\n")
    for part, texts, gold, width in final_sets() if final else development_sets():
        vocab = dict({w: i for i, w in enumerate(corpus["vocab"])})
        widths = (lambda i: width(i)) if width else None
        if widths:
            jobs = [(t, [], widths(i)) for i, t in enumerate(texts)]
        else:
            jobs = [(t, [], None) for t in texts]
        collected = data.Corpus(vocab)
        for doc, job in enumerate(jobs):
            collected.add(doc, data._tokens_of(job))
        arrays, words = collected.arrays(), list(vocab)
        print(f"\n### {part}: {len(texts)} documents\n\n{HEADER}")
        for label, predicted in (
            ("word list only", spans_from_flags(arrays, baselines.flags(arrays, words, False), texts)),
            ("word list + capital", spans_from_flags(arrays, baselines.flags(arrays, words, True), texts)),
            ("neural yardstick", spans_from_flags(arrays, neural.predict(saved, arrays, words), texts)),
            ("tagger", tagger_spans(model, texts, widths)),
            *([("tagger, round 3", tagger_spans(third, texts, widths))] if third else []),
            *([("tagger, round 2", tagger_spans(second, texts, widths))] if second else []),
            *([("tagger, round 1", tagger_spans(first, texts, widths))] if first else []),
        ):
            print(row(label, score(texts, gold, predicted, unseen)), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--final", action="store_true")
    main(parser.parse_args().final)
