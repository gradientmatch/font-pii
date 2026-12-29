"""OpenAI's Privacy Filter: token classification, decoded as its card says by a Viterbi search
that allows only whole BIOES spans, with the biases of viterbi_calibration.json."""
import json
import math

from bench import kinds
from bench.detectors.local import LocalModel, library
from bench.sets import MissingData

# The card says a document is read whole (128,000 tokens), but the attention of transformers
# 5.27 that runs on this machine holds a full square of them in memory. A token attends 128
# tokens to each side in each of 8 layers, so 1,024 tokens from the edge of a piece it comes out
# as in the whole document: pieces with 2,048 in common, the scores of each token taken from
# the piece where it sits further from the edge, give the reading of the whole (checked on
# made-up text only).
_PIECE = 4096  # the model's own `initial_context_length`
_OVERLAP = 2048


def middles(count: int, size: int, overlap: int) -> list[tuple[int, int, int, int]]:
    """(start, end, keep_from, keep_to) in tokens of overlapping pieces of `count` tokens: every
    token is kept from one piece, at least `overlap // 2` from that piece's edges unless the
    edge is the text's own."""
    firsts = [0]
    while firsts[-1] + size < count:
        firsts.append(firsts[-1] + size - overlap)
    keeps = [0] + [first + overlap // 2 for first in firsts[1:]] + [count]
    return [(first, min(first + size, count), keeps[n], keeps[n + 1])
            for n, first in enumerate(firsts)]


def _step(before: str, after: str, biases: dict) -> float | None:
    """The score of going from one tag to the next; None where BIOES does not allow it."""
    opens = before == "O" or before[0] in "ES"
    if opens:
        if after == "O":
            key = "background_stay" if before == "O" else "end_to_background"
        elif after[0] in "BS":
            key = "background_to_start" if before == "O" else "end_to_start"
        else:
            return None
    elif after[0] in "IE" and after[2:] == before[2:]:
        key = "inside_to_continue" if after[0] == "I" else "inside_to_end"
    else:
        return None
    return biases.get(f"transition_bias_{key}", 0.0)


def viterbi(scores: list[list[float]], tags: list[str], biases: dict | None = None) -> list[str]:
    """The allowed sequence of tags with the highest sum of the tokens' scores and the biases."""
    if not scores:
        return []
    biases = biases or {}
    before = [[(i, step) for i, a in enumerate(tags)
               if (step := _step(a, b, biases)) is not None] for b in tags]
    best = [s if tag == "O" or tag[0] in "BS" else -math.inf for s, tag in zip(scores[0], tags)]
    back = []
    for row in scores[1:]:
        chosen, total = [], []
        for number, allowed in enumerate(before):
            value, where = max((best[i] + step, i) for i, step in allowed)
            chosen.append(where)
            total.append(value + row[number])
        best = total
        back.append(chosen)
    last = max((i for i, tag in enumerate(tags) if tag == "O" or tag[0] in "ES"),
               key=best.__getitem__)
    path = [last]
    for chosen in reversed(back):
        path.append(chosen[path[-1]])
    return [tags[i] for i in reversed(path)]


def spans(text: str, offsets, path: list[str]) -> list[tuple[int, int, str]]:
    """(start, end, label) of the B..E and S spans of a path, without white space at the ends."""
    found, began = [], 0
    for (start, end), tag in zip(offsets, path):
        if tag[0] in "BS":
            began = start
        if tag[0] in "ES":
            a, b = began, end
            while a < b and text[a].isspace():
                a += 1
            while b > a and text[b - 1].isspace():
                b -= 1
            if a < b:
                found.append((a, b, tag[2:]))
    return found


class PrivacyFilter(LocalModel):
    folder_name, model_id = "openai-privacy-filter", "openai/privacy-filter"
    labels = kinds.PRIVACY_FILTER
    device = "cpu"  # as fast here as the Apple GPU, whose memory grows with every new shape

    def _biases(self) -> dict:
        path = self.folder / "viterbi_calibration.json"
        return json.loads(path.read_text(encoding="utf-8"))["operating_points"]["default"]["biases"]

    def _load(self) -> None:
        transformers = library("transformers")
        folder = str(self.folder)
        self.tokenizer = transformers.AutoTokenizer.from_pretrained(folder, local_files_only=True)
        # The weights are published as bfloat16. Read as such, the scores of a token here moved
        # with the length of what was read around it; in float32 they do not, and the GPU gives
        # what the CPU gives.
        torch = library("torch")
        try:
            model, info = transformers.AutoModelForTokenClassification.from_pretrained(
                folder, local_files_only=True, dtype=torch.float32, output_loading_info=True)
        except ValueError as error:  # a model type this transformers does not know
            raise MissingData(f"transformers cannot load {self.model_id}: {error}") from error
        if info["missing_keys"]:
            raise MissingData(f"{self.folder} lacks weights: {sorted(info['missing_keys'])[:3]}")
        self.tags = [model.config.id2label[i] for i in range(len(model.config.id2label))]
        self.biases = self._biases()
        self.model = model.to(self._device()).eval()

    def _how(self) -> str:
        return ("weights read as float32; constrained BIOES Viterbi with the default operating point of "
                f"viterbi_calibration.json; pieces of {_PIECE} tokens with {_OVERLAP} in "
                "common; reading in pieces was checked against a whole-document read on made-up "
                "text only")

    def _find(self, text: str) -> list[tuple[int, int, str]]:
        torch = library("torch")
        encoded = self.tokenizer(text, return_offsets_mapping=True, return_tensors="pt",
                                 verbose=False)
        offsets = encoded.pop("offset_mapping")[0].tolist()
        scores: list[list[float]] = []
        for start, end, keep_from, keep_to in middles(len(offsets), _PIECE, _OVERLAP):
            piece = {k: v[:, start:end].to(self.model.device) for k, v in encoded.items()}
            with torch.inference_mode():
                logits = self.model(**piece).logits
            scores += logits[0, keep_from - start:keep_to - start].float().log_softmax(
                -1).cpu().tolist()
        return spans(text, offsets, viterbi(scores, self.tags, self.biases))
