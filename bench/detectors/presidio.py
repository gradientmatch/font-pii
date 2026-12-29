"""Microsoft Presidio with its default English spaCy model, alone and with canpii."""
import importlib
import importlib.metadata
import sys
from pathlib import Path

from bench.sets import DATA, MissingData

MODEL = "en_core_web_lg"  # what AnalyzerEngine() loads when it is given no settings
_INSTALL = "create .venv-bench with presidio-analyzer 2.2 and the spaCy model"

# The default types whose benchmark kind is core. Left out of the defaults:
#   DATE_TIME, LOCATION, NRP, URL (and ORGANIZATION): optional kinds
#   CRYPTO: a wallet address, which is not a kind of the benchmark
#   UK_*, SG_*, AU_*, IN_* and other national types: not US or Canadian
CORE_ENTITIES = (
    "PERSON", "EMAIL_ADDRESS", "PHONE_NUMBER", "CREDIT_CARD", "US_SSN", "US_ITIN",
    "US_PASSPORT", "US_DRIVER_LICENSE", "US_BANK_NUMBER", "IBAN_CODE", "IP_ADDRESS",
    "MAC_ADDRESS", "MEDICAL_LICENSE",
)

# canpii's recognizers for Canadian identifiers, used from its unpacked source folder.
CANPII = DATA / "external" / "canpii"
CANPII_THRESHOLD = 0.4  # the score threshold canpii's readme asks for
# The Canadian types canpii adds, all of a core kind; the first two are Presidio's own.
CANPII_ENTITIES = (
    "CA_SIN", "CA_POSTAL_CODE", "CA_HEALTH_NUMBER", "CA_PASSPORT", "CA_BN",
    "CA_BANK_ACCOUNT", "CA_DRIVER_LICENSE",
)


def _import(name: str):
    try:
        return importlib.import_module(name)
    except ImportError as error:
        raise MissingData(f"{name} is not installed; {_INSTALL}") from error


class Presidio:
    """Every result is hidden, whatever its score, as in the quick start of the library."""

    options: dict = {}  # more arguments of every call to the engine

    def __init__(self, name: str, entities=None):
        # The library downloads a model it does not find, so the model is looked for first.
        self._library = _import("presidio_analyzer")
        self._model = Path(_import(MODEL).__file__).parent
        self.name, self.entities = name, entities
        self.engine = None

    def load(self) -> None:
        if self.engine is None:
            self.engine = self._library.AnalyzerEngine()

    def describe(self) -> dict:
        version = importlib.metadata.version
        asked = f"{len(self.entities)} core types" if self.entities else "all default types"
        return {
            "version": f"presidio-analyzer {version('presidio-analyzer')}, "
                       f"spaCy {version('spacy')}",
            "settings": f"model {MODEL} {version(MODEL)}; {asked}; no score cut; size counts the "
                        "model package folder, not the libraries",
            "files": [MODEL],
            "size_bytes": sum(f.stat().st_size for f in self._model.rglob("*") if f.is_file()),
        }

    def predict(self, texts: list[str]) -> list[list[tuple[int, int, str]]]:
        """Ranges are left unmerged, so the scoring still sees every name."""
        self.load()
        entities = list(self.entities) if self.entities else None
        return [sorted((r.start, r.end, "name" if r.entity_type == "PERSON" else "detail")
                       for r in self.engine.analyze(text=text, language="en", entities=entities,
                                                    **self.options))
                for text in texts]


class Canpii(Presidio):
    """Presidio with canpii's recognizers added to its engine, as canpii's readme says, and only
    results of score 0.4 or more."""

    options = {"score_threshold": CANPII_THRESHOLD}

    def __init__(self, name: str, entities=None):
        if not (CANPII / "src" / "canpii" / "__init__.py").is_file():
            raise MissingData(f"canpii is not there; unpack data/external/canpii-<commit>.tar.gz "
                              f"into {CANPII}, with the commit id in its file .commit")
        super().__init__(name, entities)
        self.added: list[str] = []

    def load(self) -> None:
        if self.engine is None:
            source = str(CANPII / "src")
            if source not in sys.path:
                sys.path.insert(0, source)
            canpii = _import("canpii")
            engine = self._library.AnalyzerEngine()
            self.added = [r.name for r in canpii.register_all(engine.registry, languages=("en",))]
            self.engine = engine

    def describe(self) -> dict:
        self.load()
        described = super().describe()
        commit = (CANPII / ".commit").read_text(encoding="utf-8").strip()
        asked = f"{len(self.entities)} core types" if self.entities else "all types"
        sources = [f for f in (CANPII / "src").rglob("*")
                   if f.is_file() and "__pycache__" not in f.parts]
        return {
            **described,
            "version": f"{described['version']}, canpii {commit[:12]}",
            "settings": f"model {MODEL} {importlib.metadata.version(MODEL)}; {asked}; canpii "
                        f"commit {commit} from its source folder, added with "
                        f"register_all(registry, languages=('en',)); score threshold "
                        f"{CANPII_THRESHOLD} on every result, Presidio's own too; register_all "
                        f"added {', '.join(self.added)}; size counts the model package folder and "
                        "canpii's source, not the libraries",
            "files": [MODEL, "canpii source"],
            "size_bytes": described["size_bytes"] + sum(f.stat().st_size for f in sources),
        }


def presidio() -> Presidio:
    return Presidio("presidio")


def presidio_core() -> Presidio:
    return Presidio("presidio-core", CORE_ENTITIES)


def presidio_canpii() -> Canpii:
    return Canpii("presidio-canpii")


def presidio_canpii_core() -> Canpii:
    return Canpii("presidio-canpii-core", CORE_ENTITIES + CANPII_ENTITIES)
