"""What the detectors of models read from a local folder share, and cutting long texts."""
import importlib
import importlib.metadata
import os

from bench import kinds
from bench.sets import DATA, ROOT, MissingData

MODELS = DATA / "models"
_INSTALL = "create .venv-bench with torch, transformers and gliner2"


def windows(offsets, size: int, overlap: int) -> list[tuple[int, int, int, float]]:
    """(start, end, keep_from, keep_to) of overlapping pieces of at most `size` units (tokens or
    words, given by their character offsets), with `overlap` units in common. Of a piece's finds,
    the ones that start in [keep_from, keep_to) are kept: the overlap is shared half and half, so
    each find comes from the piece where it sits further from the edge."""
    if not 0 <= overlap < size:
        raise ValueError("the overlap must be 0 or more and less than the size")
    firsts = [0]
    while offsets and firsts[-1] + size < len(offsets):
        firsts.append(firsts[-1] + size - overlap)
    if not offsets:
        return []
    keeps = [0] + [offsets[first + overlap // 2][0] for first in firsts[1:]] + [float("inf")]
    return [(offsets[first][0], offsets[min(first + size, len(offsets)) - 1][1],
             keeps[number], keeps[number + 1]) for number, first in enumerate(firsts)]


def kept(window, found) -> list[tuple[int, int, str]]:
    """The finds (start, end, label) of one piece, as offsets of the whole text, that the piece
    keeps."""
    start, _, keep_from, keep_to = window
    return [(start + a, start + b, label) for a, b, label in found
            if keep_from <= start + a < keep_to]


def library(name: str):
    try:
        return importlib.import_module(name)
    except ImportError as error:
        raise MissingData(f"{name} is not installed; {_INSTALL}") from error


class LocalModel:
    """A tagging model in a folder of data/models. A subclass gives the folder, the model's name,
    its label map and the libraries it needs, `_load()` and `_find(text)`, which gives
    (start, end, label) of every find."""

    folder_name = model_id = ""
    labels: dict[str, str] = {}
    libraries = ("torch", "transformers")
    device = ""  # the Apple GPU where there is one, else the CPU

    def __init__(self, name: str, core: bool = False):
        self.folder = MODELS / self.folder_name
        if not self.folder.is_dir():
            raise MissingData(f"{self.folder} is not there; download the model {self.model_id} "
                              "into it")
        # No call may reach the model hub; set before a library is imported.
        os.environ["HF_HUB_OFFLINE"] = "1"
        for needed in self.libraries:
            library(needed)
        self.name, self.core = name, core
        self.asked = [label for label, kind in self.labels.items()
                      if not core or kinds.KINDS[kind] == "core"]
        self.model = None

    def _device(self) -> str:
        if self.device:
            return self.device
        return "mps" if library("torch").backends.mps.is_available() else "cpu"

    def load(self) -> None:
        if self.model is None:
            self._load()

    def _how(self) -> str:
        """The settings particular to the model."""
        raise NotImplementedError

    def describe(self) -> dict:
        version = importlib.metadata.version
        files = [f for f in self.folder.rglob("*") if f.is_file()]
        shown = self.folder.relative_to(ROOT) if self.folder.is_relative_to(ROOT) else self.folder
        asked = f"{len(self.asked)} of {len(self.labels)} labels" if self.core \
            else f"all {len(self.labels)} labels"
        return {
            "version": ", ".join(f"{n} {version(n)}" for n in reversed(self.libraries)),
            "settings": f"{self._device()}; {asked}; {self._how()}; size counts the model "
                        "folder, not the libraries",
            "files": [str(shown)],
            "size_bytes": sum(f.stat().st_size for f in files),
        }

    def predict(self, texts: list[str]) -> list[list[tuple[int, int, str]]]:
        """Ranges are left unmerged, so the scoring still sees every name."""
        self.load()
        asked = set(self.asked)
        return [sorted((start, end, "name" if self.labels[label] == "name" else "detail")
                       for start, end, label in (self._find(text) if text.strip() else [])
                       if label in asked)
                for text in texts]
