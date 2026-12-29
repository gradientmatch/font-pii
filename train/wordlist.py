"""Word list, classes, endings and starting flags, from the training arrays and the name lists."""
import zlib
from dataclasses import dataclass

import numpy as np

from pii_font import names
from train import cues, data
from train.canadian_test import feed_words

SEED = 1
# Classes 0..5 are fixed; the rest come from clustering the training words.
UNKNOWN, END_NAME, END_WORD, LIST_FIRST, LIST_LAST, LIST_BOTH = range(6)
FIXED = 6
CENSUS_1990 = 0.3  # weight of the old first-name list beside the newer ones


@dataclass
class Limits:
    words: int = 22000
    train_words: int = 11000  # taken from the training rows; the rest comes from the name lists
    classes: int = 58
    cues: int = 1  # 0: no hand-written classes (train/cues.py)
    endings: int = 300
    rules: int = 800
    window: int = 3
    ontario: int = 1  # 0: leave the Ontario list out of the word list
    ssa: int = 1  # 0: the 1990 census first names instead of Social Security's
    surnames2010: int = 1  # 0: the 1990 census surnames instead of 2010's
    discount: float = 0.3  # weight of a listed name that its ending would find anyway
    dropout: float = 0.08  # share of name words treated as never seen, per fold
    statcan: int = 0  # 1: Statistics Canada first names as another first-name list
    seed: int = SEED  # of the clustering and of dropout
    restarts: int = 1  # clusterings tried; the tightest is kept
    hash_dropout: int = 0  # 1: which words dropout takes depends on the word only, not on the data
    places: int = 0  # most populous Canadian places put in the word list


class Lists:
    def __init__(self, ontario: bool = True, ssa: bool = True, surnames2010: bool = True,
                 statcan: bool = False):
        off = {data.ontario: not ontario, data.ssa: not ssa, data.census2010: not surnames2010}
        first, last = data.census()
        feed_first, feed_last = feed_words()
        self.first = {w: p * (CENSUS_1990 if ssa else 1) for w, p in first.items()}
        self.last = {} if surnames2010 else dict(last)
        first_lists = data.FIRST_LISTS + ([(data.statcan, 15_000)] if statcan else [])
        for target, lists in ((self.first, first_lists), (self.last, data.LAST_LISTS)):
            for read, per in lists:
                if off.get(read):
                    continue
                for w, n in read().items():
                    if n >= 20:
                        target[w] = max(target.get(w, 0.0), min(n / per, 3.0))
        self.feed_first, self.feed_last = feed_first, feed_last
        for w in feed_first:
            self.first[w] = max(self.first.get(w, 0.0), 10.0)
        for w in feed_last:
            self.last[w] = max(self.last.get(w, 0.0), 10.0)

    def list_class(self, word: str) -> int:
        first, last = self.first.get(word), self.last.get(word)
        if first is None and last is None:
            return UNKNOWN
        # Census percentages: a word that is mostly one kind gets that class.
        if last is None or (first or 0) > 4 * last:
            return LIST_FIRST
        if first is None or last > 4 * first:
            return LIST_LAST
        return LIST_BOTH

    def priority(self, weight=lambda word: 1.0) -> list[str]:
        """Listed name words, the most useful first."""
        score = {}
        for w, p in self.first.items():
            score[w] = p * 4
        for w, p in self.last.items():
            score[w] = score.get(w, 0.0) + p * 4
        for w in score:
            score[w] *= weight(w)
        for w in self.feed_first | self.feed_last:
            score[w] = 1e9
        return sorted((w for w in score if len(w) > 1), key=lambda w: (-score[w], w))


COUNTS = ("n", "first", "last", "company", "place", "cap", "before1", "before2", "after")


def word_counts(arrays: dict, vocab_size: int) -> np.ndarray:
    """counts[fold, word, statistic] over the training arrays."""
    word, label, doc = arrays["word"], arrays["label"], arrays["doc"]
    n = len(word)
    seg = np.repeat(np.arange(len(arrays["seg"]) - 1), np.diff(arrays["seg"]))
    name = (label == data.FIRST) | (label == data.LAST)

    def shifted(mask, by):
        out = np.zeros(n, bool)
        if by > 0:  # the token `by` places later
            out[:-by] = mask[by:] & (seg[by:] == seg[:-by])
        else:
            out[-by:] = mask[:by] & (seg[:by] == seg[-by:])
        return out

    punct_next = shifted(word < 0, 1)
    stats = {
        "n": np.ones(n, bool),
        "first": label == data.FIRST,
        "last": label == data.LAST,
        "company": label == data.COMPANY,
        "place": label == data.PLACE,
        "cap": (arrays["shape"] == names.CAPITALISED) | (arrays["shape"] == names.CAPS),
        "before1": shifted(name, 1),
        "before2": punct_next & shifted(name, 2),
        "after": shifted(name, -1),
    }
    out = np.zeros((data.FOLDS, vocab_size, len(COUNTS)), np.float32)
    is_word = word >= 0
    keys = (doc % data.FOLDS).astype(np.int64) * vocab_size + word
    for i, stat in enumerate(COUNTS):
        out[:, :, i] = np.bincount(
            keys[is_word & stats[stat]], minlength=data.FOLDS * vocab_size
        ).reshape(data.FOLDS, vocab_size)
    return out


def features(counts: np.ndarray, words: list[str], lists: Lists) -> np.ndarray:
    n = counts[:, 0]
    listed = np.array([w in lists.first or w in lists.last for w in words])
    prior = np.where(listed, 0.5, 0.03)
    smooth = lambda i, p: (counts[:, i] + p) / (n + 1)
    first = np.array([np.log10(lists.first.get(w, 0) + 0.001) + 3 if w in lists.first else 0 for w in words])
    last = np.array([np.log10(lists.last.get(w, 0) + 0.001) + 3 if w in lists.last else 0 for w in words])
    return np.stack([
        3.0 * smooth(1, prior * 0.6),
        3.0 * smooth(2, prior * 0.4),
        1.5 * smooth(3, 0.02),
        1.5 * smooth(4, 0.02),
        1.0 * smooth(5, 0.3),
        3.0 * smooth(6, 0.02),
        2.0 * smooth(7, 0.01),
        1.5 * smooth(8, 0.02),
        0.2 * first,
        0.2 * last,
        0.15 * np.minimum(np.log10(n + 1), 4),
    ], 1).astype(np.float32)


def nearest(x: np.ndarray, centres: np.ndarray) -> np.ndarray:
    return ((x * x).sum(1, keepdims=True) - 2 * x @ centres.T + (centres * centres).sum(1)).argmin(1)


def kmeans(x: np.ndarray, weight: np.ndarray, k: int, rounds: int = 60, seed: int = SEED,
           restarts: int = 1) -> np.ndarray:
    def spread(centres):
        return float((((x - centres[nearest(x, centres)]) ** 2).sum(1) * weight).sum())

    return min((_kmeans(x, weight, k, rounds, seed + 1000 * i) for i in range(restarts)), key=spread)


def _kmeans(x, weight, k, rounds, seed):
    rng = np.random.default_rng(seed)
    centres = [x[np.argmax(weight)]]
    distance = ((x - centres[0]) ** 2).sum(1)
    for _ in range(k - 1):  # k-means++ seeding
        p = distance * weight
        centres.append(x[rng.choice(len(x), p=p / p.sum())])
        distance = np.minimum(distance, ((x - centres[-1]) ** 2).sum(1))
    centres = np.array(centres)
    for _ in range(rounds):
        own = nearest(x, centres)
        for c in range(k):
            members = own == c
            if members.any():
                centres[c] = np.average(x[members], axis=0, weights=weight[members])
    return centres


def choose_words(total: np.ndarray, vocab: list[str], lists: Lists, limits: Limits) -> list[str]:
    name = total[:, 1] + total[:, 2]
    cap_other = np.maximum(total[:, 5] - name, 0)
    other = total[:, 0] - name
    score = 3 * name + cap_other + 0.05 * (other - cap_other)
    feed = [w for w in lists.priority() if w in lists.feed_first or w in lists.feed_last]
    chosen = dict.fromkeys(feed)
    room = min(limits.train_words, limits.words - len(chosen))
    for i in np.argsort(-score, kind="stable"):
        if room <= 0 or total[i, 0] < 2:
            if room <= 0:
                break
            continue
        if vocab[i] not in chosen:
            chosen[vocab[i]] = None
            room -= 1
    # A name whose ending already says "name" gains less from a place in the list.
    endings = pick_endings(total, vocab, set(chosen), lists, limits)

    def weight(word):
        for length in (4, 3, 2):
            if len(word) > length and word[-length:] in endings:
                return limits.discount if endings[word[-length:]] == END_NAME else 1.0
        return 1.0

    for w in lists.priority(weight):
        if len(chosen) >= limits.words:
            break
        chosen.setdefault(w)
    return list(chosen)


def pick_endings(total, vocab, listed: set, lists: Lists, limits: Limits) -> dict[str, int]:
    """Endings for unlisted words, learned from rare and unlisted words."""
    name = total[:, 1] + total[:, 2]
    stats: dict[str, list[float]] = {}
    base = [0.0, 0.0]

    def add(word, p, weight):
        base[0] += p * weight
        base[1] += weight
        for length in (2, 3, 4):
            if len(word) > length:
                entry = stats.setdefault(word[-length:], [0.0, 0.0])
                entry[0] += p * weight
                entry[1] += weight

    for i, word in enumerate(vocab):
        n = total[i, 0]
        if n and (word not in listed or n <= 2):
            add(word, name[i] / n, 1.0)
    seen = {w for w, n in zip(vocab, total[:, 0]) if n}
    for word in lists.last:
        if word not in listed and word not in seen:
            add(word, 1.0, 0.05)
    p0 = base[0] / base[1]

    def gain(entry):
        p = min(max(entry[0] / entry[1], 1e-4), 1 - 1e-4)
        return entry[1] * (p * np.log(p / p0) + (1 - p) * np.log((1 - p) / (1 - p0)))

    candidates = []
    for ending, entry in stats.items():
        if entry[1] >= 10:
            p = entry[0] / entry[1]
            if p >= 0.55:
                candidates.append((gain(entry), ending, END_NAME))
            elif p <= 0.5 * p0:
                candidates.append((gain(entry), ending, END_WORD))
    candidates.sort(key=lambda c: (-c[0], c[1]))
    return {ending: cls for _, ending, cls in candidates[: limits.endings]}


def joined(a: dict, b: dict | None) -> dict:
    """The tokens of two corpora one after the other."""
    if b is None:
        return a
    out = {key: np.concatenate([a[key], b[key]]) for key in ("word", "shape", "label", "doc", "start", "end")}
    out["seg"] = np.concatenate([a["seg"], b["seg"][1:] + len(a["word"])]).astype(np.int32)
    return out


def build(corpus: dict, limits: Limits):
    """Returns (model data without rules, arrays of states for the learner).

    corpus["extra"], if present, holds the made-up training text (train/augment.py). The word
    list and the classes come from the real rows only; the rules and starting flags from both.
    """
    lists = Lists(bool(limits.ontario), bool(limits.ssa), bool(limits.surnames2010), bool(limits.statcan))
    real = joined(corpus["train"], corpus.get("sources"))
    # With other data sets the vocabulary also holds development words; they are never counted.
    vocab = corpus["vocab"] if "sources" in corpus else corpus["vocab"][: corpus["train_vocab"]]
    train = real
    folds = word_counts(train, len(vocab))
    total = folds.sum(0)
    cue = {w: FIXED + g for w, g in cues.words(not data.ROUND3).items()} if limits.cues else {}
    first_cluster = FIXED + (len(cues.GROUPS) if limits.cues else 0)
    assert first_cluster < limits.classes <= names.BOS
    listed = choose_words(total, vocab, lists, limits)
    places = []
    if limits.places:
        for name, _ in data.canadian_places(1):
            words = data._WORD.findall(name)
            word = names.fold(words[0]) if len(words) == 1 else ""
            # A word that is also a name keeps its place among the names.
            if len(word) > 2 and lists.list_class(word) == UNKNOWN and word not in cue:
                places.append(word)
    listed = list(dict.fromkeys([*cue, *places[: limits.places], *listed]))[: limits.words]
    listed_set = set(listed)
    vocab_id = {w: i for i, w in enumerate(vocab)}

    clustered = np.array([vocab_id[w] for w in listed if w in vocab_id and total[vocab_id[w], 0] >= 5 and w not in cue])
    x = features(total[clustered], [vocab[i] for i in clustered], lists)
    centres = kmeans(x, np.sqrt(total[clustered, 0]), limits.classes - first_cluster, seed=limits.seed,
                     restarts=limits.restarts)

    def classes_from(counts, words_):
        """Class of listed words, given their training counts."""
        out = nearest(features(counts, words_, lists), centres) + first_cluster
        for i in np.flatnonzero(counts[:, 0] == 0):
            out[i] = lists.list_class(words_[i])
        for i, w in enumerate(words_):
            if w in cue:
                out[i] = cue[w]
        return out

    ids = np.array([vocab_id.get(w, -1) for w in listed])
    listed_total = np.where(ids[:, None] >= 0, total[np.maximum(ids, 0)], 0)
    full = classes_from(listed_total, listed)
    endings = pick_endings(total, vocab, listed_set, lists, limits)
    by_class = [[] for _ in range(limits.classes)]
    for word, cls in zip(listed, full):
        by_class[cls].append(word)
    # A listed word whose class is "unknown" says nothing the fallback would not.
    model = {
        "words": [" ".join(sorted(w)) for w in by_class],
        "endings": endings,
        "init": [0] * limits.classes,
        "rules": [],
    }

    # Training states, jackknifed: a document never sees counts from its own fold.
    runtime = names.Model(model)
    corpus_words = corpus["vocab"]
    fallback = names.Model(dict(model, words=[]))
    end_class = np.array([fallback.word_class(w) for w in corpus_words], np.uint8)
    rng = np.random.default_rng(limits.seed)
    fold_class = np.empty((data.FOLDS, len(vocab)), np.uint8)
    seen_ids = np.array([vocab_id[w] for w in listed if w in vocab_id])
    seen_words = [vocab[i] for i in seen_ids]
    is_name = (total[:, 1] + total[:, 2]) > 0
    for f in range(data.FOLDS):
        rest = total[seen_ids] - folds[f, seen_ids]
        if limits.hash_dropout:
            draw = np.array([zlib.crc32(f"{limits.seed} {f} {w}".encode()) for w in seen_words]) / 2 ** 32
        else:
            draw = rng.random(len(seen_ids))
        dropped = is_name[seen_ids] & (draw < limits.dropout)
        rest[dropped] = 0
        cls = classes_from(rest, seen_words)
        dropped &= ~np.array([w in cue for w in seen_words])
        fold_class[f] = end_class[: len(vocab)]
        # A dropped word, or one seen only in this fold and in no name list, is unknown.
        known = ~dropped & ((rest[:, 0] > 0) | (cls != UNKNOWN))
        fold_class[f, seen_ids[known]] = cls[known]
        # Words only in the name lists keep their list class.
        for i, w in zip(seen_ids[~known], np.array(seen_words, object)[~known]):
            fold_class[f, i] = end_class[i]

    run_class = np.array([runtime.word_class(w) for w in corpus_words], np.uint8)
    everything = joined(train, corpus.get("extra"))
    ids = np.maximum(everything["word"], 0)
    # A made-up word that no real row holds gets the class it would get at run time.
    known = ids < len(vocab)
    classes = np.where(known, fold_class[everything["doc"] % data.FOLDS, np.where(known, ids, 0)], run_class[ids])
    states = {"train": token_states(everything, classes.astype(np.uint8))}
    for part in corpus.get("parts", data.PARTS):
        states[part] = token_states(corpus[part], run_class[np.maximum(corpus[part]["word"], 0)])

    # Starting flag: the majority answer for each class and shape on the training tokens.
    k, s, gold = states["train"]
    words_mask = k < names.BOS
    key = k[words_mask].astype(np.int64) * 8 + s[words_mask]
    count = np.bincount(key, minlength=limits.classes * 8)
    named = np.bincount(key, weights=gold[words_mask], minlength=limits.classes * 8)
    init = (named * 2 > count).reshape(limits.classes, 8)
    model["init"] = [int(sum(1 << s for s in range(5) if init[c, s])) for c in range(limits.classes)]
    return model, {part: (k, s, init_flags(k, s, model["init"]), g) for part, (k, s, g) in states.items()}


def token_states(arrays: dict, word_class: np.ndarray):
    """K code, shape and expected flag of every token."""
    word = arrays["word"]
    k = np.where(word >= 0, word_class, -word - 1).astype(np.uint8)
    label = arrays["label"]
    gold = ((word >= 0) & ((label == data.FIRST) | (label == data.LAST))).astype(np.uint8)
    return k, arrays["shape"].astype(np.uint8), gold


def init_flags(k, s, init) -> np.ndarray:
    table = np.zeros((256, 8), np.uint8)
    for cls, mask in enumerate(init):
        for shape in range(5):
            table[cls, shape] = mask >> shape & 1
    return table[k, s]
