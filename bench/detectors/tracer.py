"""Perplexity's PII-Tracer, with the model code of its own folder."""
from bench import kinds
from bench.detectors.local import LocalModel, kept, library, windows

# The model reads 4,096 tokens and cuts off the rest; its card says to hand longer documents in
# pieces and says nothing more. A piece is a little short of the limit because its own reading
# of the cut text may count a token or two more.
_PIECE = 4000
_OVERLAP = 256


class Tracer(LocalModel):
    folder_name, model_id = "perplexity-pii-tracer", "perplexity-ai/PII-Tracer"
    labels = kinds.TRACER

    def _load(self) -> None:
        transformers = library("transformers")
        folder = str(self.folder)
        # trust_remote_code runs modeling_pii_masking.py of the folder, which is model code only.
        # The encoder is published as bfloat16; read in float32 it does not round the scores as
        # coarsely.
        model = transformers.AutoModel.from_pretrained(
            folder, trust_remote_code=True, local_files_only=True,
            dtype=library("torch").float32)
        model.tokenizer = transformers.AutoTokenizer.from_pretrained(
            folder, trust_remote_code=True, local_files_only=True)
        self.model = model.to(self._device()).eval()

    def _how(self) -> str:
        return (f"weights read as float32; the model's own predict(), with its Viterbi decoder; pieces of {_PIECE} tokens "
                f"with {_OVERLAP} in common")

    def _find(self, text: str) -> list[tuple[int, int, str]]:
        offsets = self.model.tokenizer(
            text, add_special_tokens=False, return_offsets_mapping=True,
            verbose=False)["offset_mapping"]
        found = []
        for window in windows(offsets, _PIECE, _OVERLAP):
            spans, _ = self.model.predict(text[window[0]:window[1]])
            found += kept(window, [(s.start, s.end, s.label) for s in spans])
        return found
