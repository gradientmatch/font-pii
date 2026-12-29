"""The yardstick: a small neural tagger that sees the same tokens of the same line. Never shipped.

    PYTHONPATH=src:. .venv/bin/python -m train.neural

It gets the same input as the rule tagger (the tokens of one line, their shapes, hidden details as
one PII token) and may use the name lists. It has no limit on words or size.
"""
import time

import numpy as np
import torch
from torch import nn

from pii_font import names
from train import augment, data, wordlist
from train.scoring import HEADER, row, score

PATH = data.WORK / "neural.pt"
SEED = 3
CHARS = 24  # characters of a word seen by the character network
KINDS = names.OTHER + 1
LISTS = 4


def device():
    return torch.device("mps" if torch.backends.mps.is_available() else "cpu")


class Tagger(nn.Module):
    def __init__(self, words: int, chars: int):
        super().__init__()
        self.word = nn.Embedding(words, 96)
        self.char = nn.Embedding(chars, 24)
        self.conv = nn.Conv1d(24, 64, 3, padding=1)
        self.shape = nn.Embedding(6, 8)
        self.kind = nn.Embedding(KINDS, 24)
        self.rnn = nn.LSTM(96 + 64 + 8 + 24 + LISTS, 160, 2, batch_first=True, bidirectional=True, dropout=0.2)
        self.out = nn.Linear(320, 1)

    def forward(self, word, shape, kind, chars, lists):
        # chars: (distinct words, CHARS); word types are encoded once per batch.
        unique, where = chars
        spelled = torch.relu(self.conv(self.char(unique).transpose(1, 2))).amax(2)
        x = torch.cat([self.word(word), spelled[where], self.shape(shape), self.kind(kind), lists], 2)
        return self.out(self.rnn(x)[0]).squeeze(2)


class Encoder:
    """Turns word ids of a corpus into the inputs of the network."""

    def __init__(self, vocab: list[str], known: dict[str, int], alphabet: dict[str, int]):
        lists = wordlist.Lists()
        n = len(vocab)
        self.embedded = np.ones(n + 1, np.int64)  # 0: not a word, 1: unknown word
        self.chars = np.zeros((n + 1, CHARS), np.int64)
        self.lists = np.zeros((n + 1, LISTS), np.float32)
        for i, w in enumerate(vocab):
            self.embedded[i] = known.get(w, 1)
            tail = w if len(w) <= CHARS else w[:CHARS // 2] + w[-CHARS // 2:]
            self.chars[i, :len(tail)] = [alphabet.get(c, 1) for c in tail]
            self.lists[i] = (w in lists.first, w in lists.last, w in lists.feed_first, w in lists.feed_last)
        self.embedded[n] = 0

    def batch(self, arrays, tokens: np.ndarray, dev, drop=None):
        """tokens: (lines, length) token indices; all lines of a batch have the same length."""
        word = arrays["word"][tokens]
        ids = np.where(word >= 0, word, len(self.embedded) - 1)
        embedded = self.embedded[ids]
        if drop is not None:  # hide some words so that the network also learns unknown ones
            embedded = np.where((embedded > 1) & (drop.random(embedded.shape) < 0.15), 1, embedded)
        kind = np.where(word >= 0, 0, -word - 1)
        unique, where = np.unique(ids, return_inverse=True)
        t = lambda a: torch.from_numpy(a).to(dev)
        return (
            t(embedded), t(arrays["shape"][tokens].astype(np.int64)), t(kind.astype(np.int64)),
            (t(self.chars[unique]), t(where.reshape(ids.shape))), t(self.lists[ids]),
        )


def batches(arrays, size: int, rng=None):
    """Token index matrices of lines of equal length, at most `size` tokens each."""
    seg = arrays["seg"]
    lengths = np.diff(seg)
    order = np.arange(len(lengths))
    if rng is not None:
        rng.shuffle(order)
    order = order[np.argsort(lengths[order], kind="stable")]
    out = []
    i = 0
    while i < len(order):
        length = lengths[order[i]]
        j = i
        while j < len(order) and lengths[order[j]] == length and j - i < max(1, size // length):
            j += 1
        out.append(seg[order[i:j]][:, None] + np.arange(length))
        i = j
    if rng is not None:
        rng.shuffle(out)
    return out


def predict(saved, arrays, vocab) -> np.ndarray:
    """Name flag of every token. vocab is the word list the arrays index."""
    dev = device()
    model = Tagger(len(saved["known"]) + 2, len(saved["alphabet"]) + 2).to(dev)
    model.load_state_dict(saved["state"])
    model.eval()
    encoder = Encoder(vocab, saved["known"], saved["alphabet"])
    flags = np.zeros(len(arrays["word"]), np.uint8)
    with torch.no_grad():
        for tokens in batches(arrays, 8192):
            flags[tokens] = (model(*encoder.batch(arrays, tokens, dev)) > 0).cpu().numpy()
    flags[arrays["word"] < 0] = 0
    return flags


def main(epochs: int = 3):
    from train.learn import EVERYDAY, GRETEL, REPLACED, WNUT, arguments, recipe, spans_from_flags, unseen_in

    torch.manual_seed(SEED)
    rng = np.random.default_rng(SEED)
    # The same training text as the tagger, made-up text included.
    corpus = augment.add(data.cache(), REPLACED / 100, EVERYDAY * 1000, WNUT, GRETEL * 1000,
                         **recipe(arguments([])))
    vocab = corpus["vocab"]
    arrays = wordlist.joined(wordlist.joined(corpus["train"], corpus.get("sources")), corpus.get("extra"))
    counts = np.bincount(arrays["word"][arrays["word"] >= 0], minlength=len(vocab))
    known = {w: i + 2 for i, w in enumerate(vocab[j] for j in np.flatnonzero(counts >= 3))}
    alphabet = {c: i + 2 for i, c in enumerate(sorted(set(names.fold("".join(names.LETTERS)))))}
    encoder = Encoder(vocab, known, alphabet)
    gold = (((arrays["label"] == data.FIRST) | (arrays["label"] == data.LAST)) & (arrays["word"] >= 0)).astype(np.float32)
    dev = device()
    model = Tagger(len(known) + 2, len(alphabet) + 2).to(dev)
    plan = batches(arrays, 4096, rng)
    optimiser = torch.optim.AdamW(model.parameters(), lr=3e-3)
    schedule = torch.optim.lr_scheduler.OneCycleLR(optimiser, 4e-3, total_steps=epochs * len(plan))
    print(f"device {dev}, words {len(known)}, batches {len(plan)}, parameters "
          f"{sum(p.numel() for p in model.parameters())}", flush=True)
    began = time.time()
    for epoch in range(epochs):
        model.train()
        rng.shuffle(plan)
        total = 0.0
        for step, tokens in enumerate(plan):
            logits = model(*encoder.batch(arrays, tokens, dev, drop=rng))
            word = torch.from_numpy((arrays["word"][tokens] >= 0).astype(np.float32)).to(dev)
            target = torch.from_numpy(gold[tokens]).to(dev)
            loss = (nn.functional.binary_cross_entropy_with_logits(logits, target, reduction="none") * word).sum()
            loss = loss / word.sum().clamp(min=1)
            optimiser.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 5.0)
            optimiser.step()
            schedule.step()
            total += float(loss.detach())
            if step % 500 == 499:
                print(f"epoch {epoch} step {step + 1} loss {total / (step + 1):.4f} {time.time() - began:.0f} s", flush=True)
        saved = {"state": model.state_dict(), "known": known, "alphabet": alphabet}
        torch.save(saved, PATH)
        unseen = unseen_in(corpus)
        print(HEADER)
        for part in corpus["parts"]:
            texts, expected = data.dev_gold(part)
            flags = predict(saved, corpus[part], vocab)
            print(row(f"neural, epoch {epoch}, {part}", score(texts, expected, spans_from_flags(corpus[part], flags, texts), unseen)), flush=True)


if __name__ == "__main__":
    main()
