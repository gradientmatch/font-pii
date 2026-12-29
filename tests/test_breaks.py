"""Where a browser may break a line without shaping it again.

HarfBuzz marks a glyph as unsafe to break before when a contextual rule matched across that
place, also when the rule changed nothing. Chromium and Firefox shape a wrapped line again only
from the nearest safe place to the break. With no safe places they shape the rest of the
paragraph for every line. With a safe place inside a detail they could keep half of a match.

CoreText gives no such marks, so only HarfBuzz is used here.
"""
import random
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from pii_font import names
from pii_font.oracle import find_spans
from pii_font.shape import font_mask
import test_details_font
import test_font
import test_names_font
from test_font import PATHS, differential_lines, expected_mask
from test_wrap import KNOWN_GAPS, _as_listed, _leaks, _shown, wrap_cases

_tmp = None


def setUpModule():
    global _tmp
    test_font.setUpModule()
    test_details_font.MODEL = names.Model.load()
    _tmp = tempfile.TemporaryDirectory()


def tearDownModule():
    _tmp.cleanup()
    test_font.tearDownModule()


def safe_points(lines):
    """For each line, the places (character numbers) where it can be broken as it is."""
    path = Path(_tmp.name) / "lines.txt"
    path.write_text("".join(line + "\n" for line in lines), encoding="utf-8")
    out = subprocess.run(
        ["hb-shape", "--shaper=ot", "--show-flags", "--no-positions", f"--text-file={path}",
         str(PATHS["ttf"])], capture_output=True, encoding="utf-8", check=True).stdout
    found = []
    for line, row in zip(lines, out.split("\n")):
        unsafe = set()
        glyphs = row[1:-1].split("|") if row[1:-1] else []
        assert len(glyphs) == len(line), (line, row)
        for glyph in glyphs:
            match = re.search(r"=(\d+)#(\d+)$", glyph)
            if match and int(match.group(2)) & 1:
                unsafe.add(int(match.group(1)))
        found.append(set(range(len(line) + 1)) - unsafe)
    return found


# -- ordinary prose ------------------------------------------------------------

_SENTENCES = """The committee met again on a cold morning to discuss the garden and the old bridge
near the river. Nobody agreed about the colour of the new benches, but everyone liked the idea
of planting more trees along the path. After lunch we walked back slowly and talked about the
weather, the harvest and the long winter ahead. Please keep this door closed while the heating
is on. The library will open at nine on weekdays and close early on Friday. Our train was late
because of the snow, so we waited in the small cafe by the station. She said that the soup
needed more salt and a little patience. If the parcel does not arrive this week, let us know and
we will send another one. Children under 12 ride free when they travel with an adult. The report
covers the second quarter and compares it with 2025. In May the museum shows maps, letters and
tools from the first settlers. You can change your settings at any time from the main menu. It
was not the answer they had hoped for, although it was an honest one. We planted 40 apple trees
behind the barn (most of them survived). The recipe takes about an hour; the bread is worth it.
Water levels in the lake are lower than usual - the engineers blame a dry spring. Thank you for
your patience while we finish the repairs. Why does the kettle always boil when the phone rings?
He left his umbrella on the bus, again. The new schedule starts next month and applies to every
team in the building."""
PROSE = [s.strip() + "." for s in re.sub(r"\s+", " ", _SENTENCES).split(". ") if s.strip()]
PROSE = [s.replace("?.", "?").replace("..", ".") for s in PROSE]


def prose_lines(count=600):
    rng = random.Random(31)
    lines = []
    while len(lines) < count:
        line = " ".join(rng.choice(PROSE) for _ in range(rng.randint(1, 6)))
        if rng.random() < 0.3:  # as a wrapped line or a title would be
            words = line.split(" ")
            line = " ".join(words[rng.randrange(len(words)):][:rng.randint(1, 14)])
        lines.append(line)
    return lines


class ProseTest(unittest.TestCase):
    def test_most_spaces_are_safe_to_break_at(self):
        model = names.Model.load()
        lines = [line for line in prose_lines() if "X" not in expected_mask(line, model)]
        self.assertGreaterEqual(len(lines), 300)
        safe = total = 0
        for line, points in zip(lines, safe_points(lines)):
            # A browser breaks behind a space, so that is the place that has to be safe.
            places = [i + 1 for i, c in enumerate(line) if c == " "]
            total += len(places)
            safe += sum(p in points for p in places)
        print(f"\nprose: {len(lines)} lines, {safe} of {total} spaces safe to break at "
              f"({safe / total:.1%})")
        self.assertGreaterEqual(safe / total, 0.9)


class MatchTest(unittest.TestCase):
    def test_no_safe_point_inside_a_match(self):
        model = names.Model.load()
        lines = (differential_lines() + test_names_font.name_lines(model, share=0.4)
                 + test_details_font.detail_lines() + test_details_font.named_lines())
        lines = [line for line in lines
                 if all(c in names.IN_FONT for c in line) and "\u00ad" not in line]
        spans = []
        for line in lines:
            found = [(a, b) for a, b, _ in find_spans(line)]
            spans.append(found + model.name_spans(line, taken=found))
        bad = []
        for line, found, points in zip(lines, spans, safe_points(lines)):
            for start, end in found:
                inside = sorted(p for p in points if start < p < end)
                if inside:
                    bad.append((line, line[start:end], inside))
        bad.sort(key=lambda b: len(b[0]))
        print(f"\nmatches: {sum(map(len, spans))} in {len(lines)} lines, "
              f"{len(bad)} with a safe point inside")
        self.assertEqual(bad[:10], [])


# -- what a browser does with a wrapped line ------------------------------------

class ReshapeTest(unittest.TestCase):
    """A break at a place that is safe keeps the whole line's glyphs. Otherwise only the text
    from the last safe point to the break, and from the break to the next safe point, is shaped
    again."""

    def test_wrapped_details(self):
        items, cases = wrap_cases()
        rng = random.Random(41)
        wrapped = []  # text, start of the item, its length, break, trailing space kept, case
        for name, kind, number, item, at, head, tail, start, length in cases:
            before = head[:start]
            after = tail[len(item) - at - 1:]
            if rng.random() < 0.7:
                before = rng.choice(PROSE) + " " + before
            if rng.random() < 0.7:
                after = after + " " + rng.choice(PROSE)
            start = len(before)
            keeps_space = length == at + 1
            wrapped.append((before + item + after, start, start + at + 1, keeps_space,
                            name, kind, number, item, at))
        texts = [w[0] for w in wrapped]
        whole = font_mask(texts, PATHS["ttf"])
        points = safe_points(texts)

        pieces, plan = [], []
        for (text, _, cut, keeps_space, *_), safe in zip(wrapped, points):
            if cut in safe:
                plan.append(None)
                continue
            first = max(p for p in safe | {0} if p <= cut)
            last = min(p for p in safe | {len(text)} if p >= cut)
            end = cut if keeps_space or text[cut - 1] != " " else cut - 1
            plan.append((first, end, last, len(pieces)))
            pieces += [text[first:end], text[cut:last]]
        again = font_mask(pieces, PATHS["ttf"])

        gaps, reshaped, masked = {}, 0, 0
        for (text, start, cut, _, name, kind, number, item, at), mask_, todo in zip(
                wrapped, whole, plan):
            stop = start + len(item)
            if _leaks(kind, item, len(item) - 1, mask_[start:stop]):
                continue  # not masked in the whole line, so nothing to lose
            masked += 1
            if todo is None:
                continue
            reshaped += 1
            first, end, last, number_of = todo
            seen = (mask_[:first] + again[number_of].ljust(cut - first, "X")  # a dropped space
                    + again[number_of + 1] + mask_[last:])
            self.assertEqual(len(seen), len(text))
            shown, masks = _shown(item, at, seen[start:cut], seen[cut:stop])
            if _leaks(kind, item, at, masks):
                shown = re.sub("#+", "#", shown)
                if kind == "email":
                    shown = re.sub("[a-z]+", "w", shown)
                key = (name, number)
                gaps.setdefault(key, set()).add(_as_listed(key, at, masks, shown))
        print(f"\nreshape: {len(wrapped)} wrapped lines, {masked} with the detail masked unwrapped, "
              f"{reshaped} of those shaped again")
        new = {key: sorted(found - set(KNOWN_GAPS.get(key, ()))) for key, found in gaps.items()}
        self.assertEqual({k: v for k, v in new.items() if v}, {})


if __name__ == "__main__":
    unittest.main()
