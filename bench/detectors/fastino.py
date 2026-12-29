"""Fastino's GLiNER2 privacy model, through the library gliner2 and from its local folder. The
library's client for a server (gliner2.api_client) is never used."""
from bench import kinds
from bench.detectors.local import LocalModel, library

THRESHOLD = 0.5  # as the card's examples
# The card says nothing of long texts; these are the defaults of the library's own reading of
# long documents, in words.
_PIECE = 384
_OVERLAP = 64


class Fastino(LocalModel):
    folder_name = "fastino-gliner2-pii"
    model_id = "fastino/gliner2-privacy-filter-PII-multi"
    labels = kinds.FASTINO
    libraries = ("torch", "transformers", "gliner2")
    # On the Apple GPU every new shape of a batch adds to the memory the process holds: over
    # the documents of RedactionBench it grew past the machine's. The CPU is about as fast.
    device = "cpu"

    def _load(self) -> None:
        model = library("gliner2").GLiNER2.from_pretrained(str(self.folder), local_files_only=True)
        self.model = model.to(self._device()).eval()

    def _how(self) -> str:
        return (f"threshold {THRESHOLD}; extract_entities_long, pieces of {_PIECE} words with "
                f"{_OVERLAP} in common")

    def _find(self, text: str) -> list[tuple[int, int, str]]:
        found = self.model.extract_entities_long(
            text, self.asked, threshold=THRESHOLD, chunk_size=_PIECE, chunk_overlap=_OVERLAP,
            include_confidence=True, include_spans=True)
        return [(one["start"], one["end"], label)
                for label, many in found["entities"].items() for one in many]
