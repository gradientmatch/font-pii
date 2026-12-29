"""CobuildX's PII extractors, with the model code of their own folders."""
import importlib.util
import inspect
from functools import partial
from types import SimpleNamespace

from bench import kinds
from bench.detectors.local import LocalModel, library
from bench.sets import MissingData


def _module(path):
    """The folder's pii.py, loaded by its path, so the folder is never on sys.path."""
    if not path.is_file():
        raise MissingData(f"{path} is not there")
    spec = importlib.util.spec_from_file_location("cobuildx_pii", path)
    made = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(made)
    return made


def _accept_device(module) -> None:
    """pii.py makes the backbone's rotary embedding again with `device="cpu"`, an argument that
    the ModernBERT of transformers 5.27 does not take (it makes it on the CPU without being
    asked). The class is given that argument, for this loaded pii.py alone: the `AutoModel`
    that its own names point to is wrapped, and the library is left as it is."""
    real = module.AutoModel

    def from_config(*args, **kwargs):
        backbone = real.from_config(*args, **kwargs)
        rotary = type(backbone.rotary_emb)
        if "device" not in inspect.signature(rotary).parameters:
            class Rotary(rotary):
                def __init__(self, config, device=None):
                    super().__init__(config)

            backbone.rotary_emb.__class__ = Rotary
        return backbone

    module.AutoModel = SimpleNamespace(from_config=from_config)


class CobuildX(LocalModel):
    model_id_of = "CobuildX-AI/cbx-pii-extractor-{}M".format
    labels = kinds.COBUILDX
    libraries = ("torch", "transformers", "safetensors")

    def __init__(self, name: str, size: int, core: bool = False):
        self.folder_name, self.model_id = f"cobuildx-pii-{size}m", self.model_id_of(size)
        super().__init__(name, core)

    def _load(self) -> None:
        library("safetensors")
        module = _module(self.folder / "pii.py")
        _accept_device(module)
        self.model = module.PIIExtractor(str(self.folder), device=self._device())

    def _how(self) -> str:
        return ("the folder's PIIExtractor as it comes, which reads up to 7,999 tokens in one "
                "pass and longer texts in pieces with 64 in common; no score cut; its rotary embedding "
                "is given the `device` argument pii.py passes and transformers 5.27 lacks")

    def _find(self, text: str) -> list[tuple[int, int, str]]:
        return [(s["start"], s["end"], s["label"]) for s in self.model.extract(text)]


DETECTORS = {f"cobuildx-{size}m{'-core' if core else ''}":
             partial(CobuildX, f"cobuildx-{size}m{'-core' if core else ''}", size, core)
             for size in (17, 32, 68) for core in (False, True)}
