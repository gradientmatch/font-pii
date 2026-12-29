"""A masking font as it is drawn: HarfBuzz shapes every line, and a character counts as hidden
when its glyph is a masking glyph."""
import re
import subprocess
import tempfile
import time

from bench.detectors.ours import line_spans, lines, version
from bench.score import merge
from bench.sets import DATA, ROOT, MissingData

# Characters that would end a line for hb-shape or for reading its output.
_BREAKS = str.maketrans({c: " " for c in "\r\x0b\x0c\x1c\x1d\x1e\x85\u2028\u2029\x00"})
# Glyphs that only exist on the way to a result; one left over means shaping stopped early.
# Copied from pii_font.shape.
_INTERMEDIATE = re.compile(r"\.(c|a|b|e|h|k|m|x|s[0-9]|nm|ni|nn|v|w|hn|hm|hw)$|^(nc|dc)\.")
_BATCH = 20_000


def wrap(line: str, width: int) -> list[tuple[int, str]]:
    """Greedy wrap as a browser does it: at a space, or after a hyphen. Long words overflow."""
    # Copied from train/data.py: the benchmark works without the training code.
    pieces, start, n = [], 0, len(line)
    while n - start > width:
        cut = None
        for i in range(start + width, start, -1):
            if line[i] == " ":
                cut = (i, i + 1)
                break
            if line[i - 1] == "-" and i - 1 > start:
                cut = (i, i)
                break
        if cut is None:
            for i in range(start + width + 1, n):
                if line[i] == " ":
                    cut = (i, i + 1)
                    break
        if cut is None:
            break
        pieces.append((start, line[start:cut[0]]))
        start = cut[1]
    pieces.append((start, line[start:]))
    return pieces


def shape(rows: list[str], font) -> list[list[tuple[str, int]]]:
    """(glyph, cluster) of every line, with clusters counted in characters."""
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".txt",
                                     newline="\n") as handle:
        handle.write("".join(row + "\n" for row in rows))
        handle.flush()
        result = subprocess.run(
            ["hb-shape", "--no-positions", f"--text-file={handle.name}", str(font)],
            capture_output=True, check=True)
    out = result.stdout.decode("utf-8").split("\n")[:-1]
    if len(out) != len(rows):
        raise ValueError(f"{len(rows)} lines in, {len(out)} lines out: {result.stderr!r}")
    return [_parse(row) for row in out]


def _parse(row: str) -> list[tuple[str, int]]:
    glyphs = []
    for item in row[1:-1].split("|") if row[1:-1] else []:
        glyph, _, cluster = item.rpartition("=")
        glyphs.append((glyph, int(cluster)))
    return glyphs


def hidden_runs(line: str, glyphs, hidden, name_glyph) -> list[tuple[int, int, bool]]:
    """(start, end, has a name glyph) of every unbroken run of hidden characters.

    A character without a glyph of its own goes with the glyph before it.
    """
    clusters: dict[int, list[str]] = {}
    for glyph, cluster in glyphs:
        clusters.setdefault(cluster, []).append(glyph)
    if any(not 0 <= c < len(line) for c in clusters):
        raise ValueError(f"cluster outside the line: {line!r}")
    runs, own, inside = [], [], False
    for place in range(len(line)):
        own = clusters.get(place, own)
        if not any(hidden(g) for g in own):
            inside = False
            continue
        named = any(name_glyph(g) for g in own)
        if inside:
            runs[-1] = (runs[-1][0], place + 1, runs[-1][2] or named)
        else:
            runs.append((place, place + 1, named))
        inside = True
    return runs


class FontDetector:
    """`hidden` and `name_glyph` judge a glyph name. A font that cannot tell names from details
    (`name_glyph` is None) gets the kind the reference detector gives the same characters."""

    def __init__(self, name, font_path, hidden, name_glyph, wrap=None, settings=""):
        if not font_path.is_file():
            raise MissingData(f"{font_path} is not there; build or download the font")
        self.name = f"{name}@{wrap}" if wrap else name
        self.font, self.hidden, self.name_glyph, self.wrap = font_path, hidden, name_glyph, wrap
        self.settings = settings
        self.overhead_seconds = 0.0  # time of the last predict that the font does not need

    def describe(self) -> dict:
        width = f"; lines wrapped to {self.wrap} characters" if self.wrap else ""
        hb = subprocess.run(["hb-shape", "--version"], capture_output=True, text=True,
                            check=True).stdout.split("\n")[0]
        return {
            "version": version([self.font]),
            "settings": f"{hb}, default features; {self.settings}{width}",
            "files": [str(self.font.relative_to(ROOT))],
            "size_bytes": self.font.stat().st_size,
        }

    def predict(self, texts: list[str]) -> list[list[tuple[int, int, str | None]]]:
        self.overhead_seconds = 0.0
        pieces = []  # (document, offset of the line, place of the piece in it, line, piece)
        for number, text in enumerate(texts):
            for offset, line in lines(text):
                for start, piece in wrap(line, self.wrap) if self.wrap else [(0, line)]:
                    pieces.append((number, offset, start, line, piece))
        ranges, cache = [[] for _ in texts], {}
        for first in range(0, len(pieces), _BATCH):
            batch = pieces[first:first + _BATCH]
            shaped = shape([p[4].translate(_BREAKS) for p in batch], self.font)
            for (number, offset, start, line, piece), glyphs in zip(batch, shaped):
                for a, b, named in self._runs(piece, glyphs):
                    kind = self._kind(line, start + a, start + b, named, cache)
                    ranges[number].append((offset + start + a, offset + start + b, kind))
        return [merge(r) for r in ranges]

    def _runs(self, piece: str, glyphs):
        if self.name_glyph is None:
            left = [g for g, _ in glyphs if _INTERMEDIATE.search(g)]
            if left:
                raise ValueError(f"intermediate glyphs {left} left in {piece!r}")
            return hidden_runs(piece, glyphs, self.hidden, lambda g: False)
        runs = hidden_runs(piece, glyphs, self.hidden, self.name_glyph)
        return [(a, a + len(piece[a:b].rstrip()), named) for a, b, named in runs]

    def _kind(self, line, start, end, named, cache) -> str:
        if self.name_glyph is not None:
            return "name" if named else "detail"
        began = time.perf_counter()
        if line not in cache:
            cache[line] = line_spans(line)[1]
        inside = any(a <= start and end <= b for a, b in cache[line])
        self.overhead_seconds += time.perf_counter() - began
        return "name" if inside else "detail"


def pii_font(width: int | None = None) -> FontDetector:
    """This project's font, built."""
    return FontDetector(
        "pii-font", ROOT / "build" / "PIIMono.ttf",
        lambda g: g.endswith(".T") or g == "block", None, width,
        "hidden glyphs: *.T and block; the font does not tell names from details, so each hidden "
        "run has the kind the reference detector gives the same characters")


def cloaked_sans_pii(width: int | None = None) -> FontDetector:
    """Cloaked Sans PII, downloaded."""
    def suffix(glyph: str) -> str:
        return glyph.rpartition(".")[2] if "." in glyph else ""

    return FontDetector(
        "cloaked-sans-pii", DATA / "cloaked-sans-pii" / "CloakedSansPII.ttf",
        lambda g: suffix(g) in ("person", "pii", "gap"), lambda g: suffix(g) == "person", width,
        "hidden glyphs: *.person, *.pii, *.gap; a run with a .person glyph is a name; trailing "
        "spaces cut")
