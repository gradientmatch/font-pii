"""GLiNER models, read from local folders only."""
import bisect
import importlib
import importlib.metadata
import json
import os
import re

from bench import kinds
from bench.detectors.local import kept, windows
from bench.sets import DATA, ROOT, MissingData

MODELS = DATA / "models"
THRESHOLD = 0.3
_BATCH = 8
_FLAT = False  # keep finds that overlap: only the characters hidden count here
_MAX_LEN = 384  # when a model folder does not say
_INSTALL = "create .venv-bench with gliner and torch"

_SMALL = ("knowledgator-gliner-pii-small-v1.0", "knowledgator/gliner-pii-small-v1.0")
_NVIDIA = ("nvidia-gliner-pii", "nvidia/gliner-PII")
_GRETEL = ("gretel-gliner-bi-large", "gretelai/gretel-gliner-bi-large-v1.0")

# What a model's card asks for where it is not the above, by folder. Gretel's is a bi-encoder:
# the tokenizer of its label encoder is a folder of its own. Its card gives the threshold 0.7
# and says nothing of long texts, so its pieces have words in common. All its weights must be
# in its file (`strict`).
# It runs on the CPU: on the Apple GPU the memory a process holds grows with every new shape of a
# batch, and the CPU is about as fast.
_OWN = {_GRETEL[0]: {"threshold": 0.7, "overlap": 64, "device": "cpu",
                     "labels_tokenizer": "baai-bge-base-en-v1.5-tokenizer"}}

# The labels of the model's card, without "first name" and "last name": asked for together with
# "name", the model gives the surname alone and loses the given name. On the development half
# of formats-us-ca that hid 61% of names; without the two labels, and with overlapping finds
# kept (_FLAT), 88%. Both choices were made there, for the model's best score.
_SMALL_LABELS = (
    "name", "name medical professional", "dob", "age", "gender",
    "marital status", "email address", "phone number", "ip address", "url", "location address",
    "location street", "location city", "location state", "location country", "location zip",
    "account number", "bank account", "routing number", "credit card", "credit card expiration",
    "cvv", "ssn", "money", "condition", "medical process", "drug", "dose", "blood type",
    "injury", "organization medical facility", "healthcare number", "medical code",
    "passport number", "driver license", "username", "password", "vehicle id")
_SMALL_CORE = (
    "name", "name medical professional", "dob", "email address",
    "phone number", "ip address", "location address", "location street", "location zip",
    "account number", "bank account", "credit card", "cvv", "ssn", "healthcare number",
    "passport number", "driver license", "username", "password", "vehicle id")
_SMALL_NAMES = ("name", "name medical professional")
_NVIDIA_LABELS = tuple(kinds.NEMOTRON)
_NVIDIA_CORE = tuple(k for k, v in kinds.NEMOTRON.items() if kinds.KINDS[v] == "core")
_NVIDIA_NAMES = ("first_name", "last_name")
# The labels of the example of Gretel's card, in its order.
_GRETEL_LABELS = tuple("""medical_record_number date_of_birth ssn date first_name email
last_name customer_id employee_id name street_address phone_number ipv4 credit_card_number
license_plate address user_name device_identifier bank_routing_number date_time company_name
unique_identifier biometric_identifier account_number city certificate_license_number time
postcode vehicle_identifier coordinate country api_key ipv6 password
health_plan_beneficiary_number national_id tax_id url state swift_bic cvv pin""".split())
_GRETEL_CORE = tuple(k for k in _GRETEL_LABELS if kinds.KINDS[kinds.GRETEL[k]] == "core")
_GRETEL_NAMES = ("name", "first_name", "last_name")

# name, (folder, model), labels, the labels that mean a person's name
DETECTORS = (
    ("gliner-pii-small", _SMALL, _SMALL_LABELS, _SMALL_NAMES),
    ("gliner-pii-small-core", _SMALL, _SMALL_CORE, _SMALL_NAMES),
    ("gliner-nvidia", _NVIDIA, _NVIDIA_LABELS, _NVIDIA_NAMES),
    ("gliner-nvidia-core", _NVIDIA, _NVIDIA_CORE, _NVIDIA_NAMES),
    ("gliner-gretel", _GRETEL, _GRETEL_LABELS, _GRETEL_NAMES),
    ("gliner-gretel-core", _GRETEL, _GRETEL_CORE, _GRETEL_NAMES),
)


def pieces(text: str, limit: int, split=None) -> list[tuple[int, str]]:
    """(offset, piece) with at most `limit` words each, cut at line breaks where possible, else
    at white space. `split(line)` gives the (start, end) of the model's own words; a
    white-space word then counts as many words as the model makes of it, and is never cut."""
    spans: list[list[int]] = []  # [start, end, words] of each piece
    offset = 0
    for line in text.split("\n"):
        words = [(m.start(), m.end()) for m in re.finditer(r"\S+", line)]
        weights = [1] * len(words)
        if split and words:
            starts = sorted(start for start, _ in split(line))
            weights = [max(1, bisect.bisect_left(starts, end) - bisect.bisect_left(starts, start))
                       for start, end in words]
        if words and spans and spans[-1][2] + sum(weights) <= limit:
            spans[-1][1] = offset + words[-1][1]
            spans[-1][2] += sum(weights)
        else:
            piece = None
            for (start, end), weight in zip(words, weights):
                if piece is None or piece[2] + weight > limit:
                    piece = [offset + start, offset + end, weight]
                    spans.append(piece)
                else:
                    piece[1], piece[2] = offset + end, piece[2] + weight
        offset += len(line) + 1
    return [(start, text[start:end]) for start, end, _ in spans]


def _import(name: str):
    try:
        return importlib.import_module(name)
    except ImportError as error:
        raise MissingData(f"{name} is not installed; {_INSTALL}") from error


class Gliner:
    def __init__(self, name: str, source: tuple[str, str], labels, name_labels):
        folder, model_id = source
        self.folder = MODELS / folder
        if not self.folder.is_dir():
            raise MissingData(f"{self.folder} is not there; download the model {model_id} into it")
        own = _OWN.get(folder, {})
        self.threshold = own.get("threshold", THRESHOLD)
        self.overlap = own.get("overlap", 0)
        self.labels_tokenizer = own.get("labels_tokenizer")
        self.device = own.get("device")
        if self.labels_tokenizer and not (MODELS / self.labels_tokenizer).is_dir():
            raise MissingData(f"{MODELS / self.labels_tokenizer} is not there; download the "
                              f"tokenizer of the label encoder of {model_id} into it")
        # No call may reach the model hub; set before the library is imported.
        os.environ["HF_HUB_OFFLINE"] = "1"
        self._library = _import("gliner")
        self.name, self.labels, self.name_labels = name, list(labels), set(name_labels)
        # Until the model is loaded its own word splitter is not known, so white-space words
        # are counted, with a wide margin for the punctuation the model counts as words.
        self.limit, self.split, self.counted = int(0.6 * self._max_len()), None, "white-space"
        self.model = None

    def _max_len(self) -> int:
        config = self.folder / "gliner_config.json"
        if not config.is_file():
            return _MAX_LEN
        return json.loads(config.read_text(encoding="utf-8")).get("max_len") or _MAX_LEN

    def _device(self) -> str:
        if self.device:
            return self.device
        return "mps" if _import("torch").backends.mps.is_available() else "cpu"

    def load(self) -> None:
        if self.model is None:
            options = {}
            if self.labels_tokenizer:
                tokenizer = _import("transformers").AutoTokenizer.from_pretrained(
                    str(MODELS / self.labels_tokenizer), local_files_only=True)
                options = {"labels_tokenizer": tokenizer, "strict": True}
            model = self._library.GLiNER.from_pretrained(
                str(self.folder), local_files_only=True, **options)
            self.model = model.to(self._device())
            self.model.eval()
            splitter = getattr(getattr(self.model, "data_processor", None), "words_splitter", None)
            if splitter is not None:
                self.split = lambda line: [(start, end) for _, start, end in splitter(line)]
                self.limit, self.counted = int(0.9 * self._max_len()), "model"

    def describe(self) -> dict:
        version = importlib.metadata.version
        folders = [self.folder]
        if self.labels_tokenizer:
            folders.append(MODELS / self.labels_tokenizer)
        files = [f for folder in folders for f in folder.rglob("*") if f.is_file()]
        shown = self.folder.relative_to(ROOT) if self.folder.is_relative_to(ROOT) else self.folder
        return {
            "version": f"gliner {version('gliner')}, torch {version('torch')}",
            "settings": f"{self._device()}; threshold {self.threshold}; {len(self.labels)} labels; "
                        "overlapping finds kept; "
                        f"pieces of {self.limit} {self.counted} words"
                        f"{f' with {self.overlap} in common' if self.overlap else ''}; size counts the model folder, not the "
                        "libraries",
            "files": [str(shown)],
            "size_bytes": sum(f.stat().st_size for f in files),
        }

    def _run(self, texts: list[str]) -> list[list[dict]]:
        if not texts:
            return []
        for call in ("inference", "run"):  # the name of the batched call changed over versions
            if hasattr(self.model, call):
                return getattr(self.model, call)(
                    texts, self.labels, threshold=self.threshold, batch_size=_BATCH, flat_ner=_FLAT)
        found = []
        for first in range(0, len(texts), _BATCH):
            found += self.model.batch_predict_entities(
                texts[first:first + _BATCH], self.labels, threshold=self.threshold, flat_ner=_FLAT)
        return found

    def predict(self, texts: list[str]) -> list[list[tuple[int, int, str]]]:
        """Ranges are left unmerged, so the scoring still sees every name."""
        self.load()
        if self.overlap:
            return self._predict_overlapping(texts)
        cut = [(number, offset, piece) for number, text in enumerate(texts)
               for offset, piece in pieces(text, self.limit, self.split)]
        # Pieces of like length go to the model together: a batch is padded to its longest.
        cut.sort(key=lambda piece: len(piece[2]))
        found = self._run([piece for _, _, piece in cut])
        if len(found) != len(cut):
            raise ValueError(f"{len(cut)} pieces in, {len(found)} results out")
        ranges = [[] for _ in texts]
        for (number, offset, _), spans in zip(cut, found):
            ranges[number] += [
                (offset + s["start"], offset + s["end"],
                 "name" if s["label"] in self.name_labels else "detail") for s in spans]
        return [sorted(r) for r in ranges]

    def _predict_overlapping(self, texts: list[str]) -> list[list[tuple[int, int, str]]]:
        """As predict, with pieces that have `overlap` of the model's words in common."""
        split = self.split or (lambda text: [m.span() for m in re.finditer(r"\S+", text)])
        cut = [(number, window) for number, text in enumerate(texts)
               for window in windows(split(text), self.limit, self.overlap)]
        cut.sort(key=lambda piece: piece[1][1] - piece[1][0])
        found = self._run([texts[number][window[0]:window[1]] for number, window in cut])
        if len(found) != len(cut):
            raise ValueError(f"{len(cut)} pieces in, {len(found)} results out")
        ranges = [[] for _ in texts]
        for (number, window), spans in zip(cut, found):
            ranges[number] += [
                (start, end, "name" if label in self.name_labels else "detail")
                for start, end, label in kept(
                    window, [(s["start"], s["end"], s["label"]) for s in spans])]
        return [sorted(r) for r in ranges]
