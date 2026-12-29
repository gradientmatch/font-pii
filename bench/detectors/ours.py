"""This project's detector as the Python reference reads a line: details first, then names."""
import hashlib
from pathlib import Path

from pii_font import names, oracle

from bench.score import merge
from bench.sets import ROOT

WOFF2 = ROOT / "build" / "PIIMono.woff2"
_SOURCES = [Path(oracle.__file__), Path(names.__file__), names.MODEL_PATH]


def version(paths) -> str:
    """A short digest of the files that make a detector."""
    digest = hashlib.sha256()
    for path in paths:
        digest.update(Path(path).read_bytes())
    return digest.hexdigest()[:12]


def line_spans(line: str) -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
    """The details and the names in one line."""
    details = [(start, end) for start, end, _ in oracle.find_spans(line)]
    return details, names.name_spans(line, details)


def lines(text: str):
    """(offset, line) for every line of a document."""
    offset = 0
    for line in text.split("\n"):
        yield offset, line
        offset += len(line) + 1


class Reference:
    name = "pii-font-reference"

    def describe(self) -> dict:
        files = [WOFF2] if WOFF2.is_file() else []
        return {
            "version": version(_SOURCES),
            "settings": "defaults; one line at a time",
            "files": [str(f.relative_to(ROOT)) for f in files],
            "size_bytes": sum(f.stat().st_size for f in files),
        }

    def predict(self, texts: list[str]) -> list[list[tuple[int, int, str | None]]]:
        return [self._document(text) for text in texts]

    def _document(self, text: str):
        ranges = []
        for offset, line in lines(text):
            details, found = line_spans(line)
            ranges += [(offset + a, offset + b, "detail") for a, b in details]
            ranges += [(offset + a, offset + b, "name") for a, b in found]
        return merge(ranges)
