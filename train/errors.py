"""Prints a fixed random sample of the tagger's errors on a development set.

    PYTHONPATH=src:. .venv/bin/python -m train.errors dev_us 100

Each line shows the visual line around the error: [[...]] is what was expected, {{...}} what the
model said, <...> what the oracle had already hidden. Never run on a test set.
"""
import random
import sys

from pii_font import names
from train import data

SEED = 5


def predict_lines(model, text, width=None):
    """(offset, line, hidden spans, name spans) for every line of a document."""
    for offset, line in data.lines(text, width):
        taken = data.taken_spans(line)
        yield offset, line, taken, model.name_spans(line, taken)


def errors(part: str, model):
    texts, gold = data.dev_gold(part)
    out = []
    for doc, (text, expected) in enumerate(zip(texts, gold)):
        lines = list(predict_lines(model, text))
        got = {(o + a, o + b) for o, _, _, spans in lines for a, b in spans}
        want = set(expected)
        for kind, span in [("missed", s) for s in sorted(want - got)] + [("false", s) for s in sorted(got - want)]:
            out.append((doc, kind, span, lines, want, got))
    return out


def show(text, kind, span, lines, want, got) -> str:
    offset, line, taken = next((o, l, t) for o, l, t, _ in lines if o <= span[0] <= o + len(l))
    marks = []
    for spans, pair, shift in ((want, ("[[", "]]"), 0), (got, ("{{", "}}"), 0), (taken, ("<", ">"), offset)):
        for a, b in spans:
            a, b = a + shift - offset, b + shift - offset
            if 0 <= a and b <= len(line):
                marks += [(a, pair[0], 1), (b, pair[1], 0)]
    out, at = "", 0
    for position, mark, _ in sorted(marks, key=lambda m: (m[0], m[2])):
        out += line[at:position] + mark
        at = position
    out += line[at:]
    focus = out.find(line[span[0] - offset:span[1] - offset])
    start = max(0, focus - 90)
    return f"{kind:6} {text[span[0]:span[1]]!r:28} | {out[start:start + 200]}"


if __name__ == "__main__":
    part = sys.argv[1] if len(sys.argv) > 1 else "dev_us"
    count = int(sys.argv[2]) if len(sys.argv) > 2 else 100
    found = errors(part, names.Model.load())
    texts, _ = data.dev_gold(part)
    print(len(found), "errors;", {k: sum(e[1] == k for e in found) for k in ("missed", "false")})
    for i, (doc, kind, span, lines, want, got) in enumerate(random.Random(SEED).sample(found, min(count, len(found)))):
        print(f"{i + 1:3} {show(texts[doc], kind, span, lines, want, got)}")
