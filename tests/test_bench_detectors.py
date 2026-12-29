"""The baseline detectors, with stand-ins for their libraries, and what `run` and `report` do
with them."""
import contextlib
import importlib
import io
import json
import os
import re
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

from bench import kinds, report, run, seen, sets
from bench.detectors import (DETECTORS, cobuildx, gliner, local, make, presidio,
                             privacy_filter)
from bench.score import Detail, score_set

presidio_module = importlib.import_module("bench.detectors.presidio")

SIX = ("presidio", "presidio-core", "gliner-pii-small", "gliner-pii-small-core",
       "gliner-nvidia", "gliner-nvidia-core")
VERSIONS = {"presidio-analyzer": "2.2.0", "spacy": "3.8.0", "en_core_web_lg": "3.8.1",
            "gliner": "0.2.0", "torch": "2.5.0"}


def module(name, **members):
    made = types.ModuleType(name)
    made.__dict__.update(members)
    return made


class Result:
    def __init__(self, entity_type, start, end, score=0.01):
        self.entity_type, self.start, self.end, self.score = entity_type, start, end, score


class Engine:
    made = 0
    asked: list = []

    def __init__(self):
        Engine.made += 1

    def analyze(self, text, language, entities):
        Engine.asked.append((language, entities))
        at = text.find("Ann")
        if at < 0:
            return []
        return [Result("PERSON", at, at + 3), Result("URL", at + 3, at + 8, 1.0)]


@contextlib.contextmanager
def fake_presidio(engine=Engine, model=True):
    """A stand-in library and spaCy model package of 7 bytes."""
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / "weights").write_bytes(b"1234567")
        modules = {
            "presidio_analyzer": module("presidio_analyzer", AnalyzerEngine=engine),
            "en_core_web_lg": module("en_core_web_lg", __file__=f"{folder}/__init__.py")
            if model else None,
        }
        with mock.patch.dict(sys.modules, modules), \
                mock.patch("importlib.metadata.version", VERSIONS.__getitem__):
            yield


class Presidio(unittest.TestCase):
    def setUp(self):
        Engine.made, Engine.asked = 0, []

    def test_every_result_is_hidden_and_only_persons_are_names(self):
        with fake_presidio():
            detector = make("presidio")
            self.assertEqual(Engine.made, 0)
            got = detector.predict(["hi Ann.com", "nothing"])
        self.assertEqual(got, [[(3, 6, "name"), (6, 11, "detail")], []])
        self.assertEqual(Engine.asked, [("en", None)] * 2)

    def test_core_asks_only_for_core_types(self):
        with fake_presidio():
            make("presidio-core").predict(["hi Ann"])
        asked = Engine.asked[0][1]
        self.assertEqual(len(asked), 13)
        self.assertFalse({"DATE_TIME", "LOCATION", "NRP", "URL"} & set(asked))

    def test_the_engine_is_made_once(self):
        with fake_presidio():
            detector = make("presidio")
            detector.load()
            detector.predict(["a"])
            detector.predict(["b"])
        self.assertEqual(Engine.made, 1)

    def test_describe_counts_the_model_folder(self):
        with fake_presidio():
            got = make("presidio").describe()
        self.assertEqual(got["size_bytes"], 7)
        self.assertEqual(got["files"], ["en_core_web_lg"])
        for part in ("2.2.0", "3.8.0"):
            self.assertIn(part, got["version"])
        self.assertIn("en_core_web_lg 3.8.1", got["settings"])
        self.assertIn("not the libraries", got["settings"])

    def test_missing_library(self):
        with mock.patch.dict(sys.modules, {"presidio_analyzer": None}):
            with self.assertRaisesRegex(sets.MissingData, r"\.venv-bench"):
                make("presidio")

    def test_missing_model_is_not_left_to_the_library_to_download(self):
        with fake_presidio(model=False):
            with self.assertRaisesRegex(sets.MissingData, "en_core_web_lg"):
                make("presidio")
        self.assertEqual(Engine.made, 0)


class Recognizer:
    def __init__(self, name):
        self.name = name


class RegistryEngine(Engine):
    """An engine with a registry, as canpii adds to it."""

    def __init__(self):
        super().__init__()
        self.registry = object()

    def analyze(self, text, language, entities, score_threshold=None):
        Engine.asked.append((language, entities, score_threshold))
        return [Result("PERSON", 0, 3), Result("CA_BN", 4, 7)]


@contextlib.contextmanager
def fake_canpii(folder=None):
    """A stand-in canpii and its source folder; gives the calls of register_all."""
    calls = []

    def register_all(registry, languages):
        calls.append((registry, languages))
        return [Recognizer("CaPassportRecognizer"), Recognizer("CaSinRecognizer"),
                Recognizer("CaPostalCodeRecognizer")]

    with tempfile.TemporaryDirectory() as made:
        source = Path(made) / "src" / "canpii"
        source.mkdir(parents=True)
        (source / "__init__.py").write_text("12345", encoding="utf-8")
        (Path(made) / ".commit").write_text("abc123\n", encoding="utf-8")
        with mock.patch.object(presidio_module, "CANPII", Path(folder or made)), \
                mock.patch.dict(sys.modules,
                                {"canpii": module("canpii", register_all=register_all)}), \
                mock.patch.object(sys, "path", list(sys.path)):
            yield calls


class Canpii(unittest.TestCase):
    def setUp(self):
        Engine.made, Engine.asked = 0, []

    def test_recognizers_are_added_once_and_the_threshold_is_asked(self):
        with fake_presidio(RegistryEngine), fake_canpii() as calls:
            detector = make("presidio-canpii")
            self.assertEqual(Engine.made, 0)
            got = detector.predict(["Ann 123", "Ann 456"])
            detector.load()
        self.assertEqual(got[0], [(0, 3, "name"), (4, 7, "detail")])
        self.assertEqual(Engine.asked, [("en", None, 0.4)] * 2)
        self.assertEqual([languages for _, languages in calls], [("en",)])
        self.assertIs(calls[0][0], detector.engine.registry)

    def test_core_also_asks_for_the_canadian_types(self):
        with fake_presidio(RegistryEngine), fake_canpii():
            make("presidio-canpii-core").predict(["Ann 123"])
        asked = Engine.asked[0][1]
        self.assertEqual(asked, list(presidio_module.CORE_ENTITIES) + [
            "CA_SIN", "CA_POSTAL_CODE", "CA_HEALTH_NUMBER", "CA_PASSPORT", "CA_BN",
            "CA_BANK_ACCOUNT", "CA_DRIVER_LICENSE"])

    def test_describe_names_the_commit_the_threshold_and_what_was_added(self):
        with fake_presidio(RegistryEngine), fake_canpii():
            described = make("presidio-canpii").describe()
        for part in ("abc123", "0.4", "CaSinRecognizer", "CaPostalCodeRecognizer"):
            self.assertIn(part, described["settings"])
        self.assertEqual(described["files"], ["en_core_web_lg", "canpii source"])
        self.assertEqual(described["size_bytes"], 7 + 5)

    def test_missing_folder_says_what_to_unpack_where(self):
        with fake_presidio(RegistryEngine), fake_canpii("/nowhere/canpii"):
            with self.assertRaisesRegex(sets.MissingData, "unpack.*canpii.*/nowhere/canpii"):
                make("presidio-canpii")

    def test_who_saw_the_canpii_set(self):
        names = ("pii-font", "presidio", "presidio-canpii", "presidio-canpii-core")
        self.assertEqual(seen.note("formats-canpii", names),
                         "Seen in training. pii-font: not used in training or tuning; its makers read its "
                         "scores; presidio: not known; "
                         "presidio-canpii, presidio-canpii-core: its makers wrote this set.")


class Model:
    """Finds every "Ann" as a first name and every "Rome" as a city."""
    calls: list = []
    loaded: list = []

    @classmethod
    def from_pretrained(cls, path, **options):
        cls.loaded.append((path, options))
        return cls()

    def to(self, device):
        self.device = device
        return self

    def eval(self):
        return self

    def find(self, texts, labels, threshold, flat_ner=None):
        Model.calls.append((list(texts), list(labels), threshold))
        Model.flat.append(flat_ner)
        found = []
        for text in texts:
            spans = []
            for word, label in (("Ann", "first_name"), ("Rome", "city")):
                at = text.find(word)
                while at >= 0:
                    spans.append({"start": at, "end": at + len(word), "label": label, "score": 1})
                    at = text.find(word, at + 1)
            found.append(spans)
        return found


class NewModel(Model):
    def run(self, texts, labels, threshold, batch_size, flat_ner):
        assert batch_size == 8
        return self.find(texts, labels, threshold, flat_ner)


class NewestModel(Model):
    """The call is named `inference`, and the model has its own word splitter."""
    data_processor = types.SimpleNamespace(words_splitter=lambda line: [
        (m.group(), m.start(), m.end()) for m in re.finditer(r"\w+|[^\w\s]", line)])

    def inference(self, texts, labels, threshold, batch_size, flat_ner):
        assert batch_size == 8
        return self.find(texts, labels, threshold, flat_ner)


class OldModel(Model):
    def batch_predict_entities(self, texts, labels, threshold, flat_ner):
        assert len(texts) <= 8
        return self.find(texts, labels, threshold, flat_ner)


@contextlib.contextmanager
def fake_gliner(model=NewModel, max_len=None, mps=False):
    """A stand-in library, torch and local model folders."""
    Model.calls, Model.loaded, Model.flat = [], [], []
    torch = module("torch", backends=types.SimpleNamespace(
        mps=types.SimpleNamespace(is_available=lambda: mps)))
    with tempfile.TemporaryDirectory() as folder:
        for name in ("knowledgator-gliner-pii-small-v1.0", "nvidia-gliner-pii"):
            (Path(folder) / name).mkdir()
            (Path(folder) / name / "weights").write_bytes(b"12345")
            if max_len:
                (Path(folder) / name / "gliner_config.json").write_text(
                    json.dumps({"max_len": max_len}), encoding="utf-8")
        with mock.patch.object(gliner, "MODELS", Path(folder)), \
                mock.patch.dict(sys.modules, {"gliner": module("gliner", GLiNER=model),
                                              "torch": torch}), \
                mock.patch.dict("os.environ"), \
                mock.patch("importlib.metadata.version", VERSIONS.__getitem__):
            yield Path(folder)


class Pieces(unittest.TestCase):
    def check(self, text, limit):
        got = gliner.pieces(text, limit)
        for offset, piece in got:
            self.assertEqual(text[offset:offset + len(piece)], piece)
            self.assertLessEqual(len(piece.split()), limit)
        self.assertEqual([w for _, p in got for w in p.split()], text.split())
        return [piece for _, piece in got]

    def test_short_text_is_one_piece(self):
        self.assertEqual(self.check("a b\nc d", 4), ["a b\nc d"])

    def test_cuts_at_line_breaks_where_possible(self):
        self.assertEqual(self.check("a b\nc d\ne", 3), ["a b", "c d\ne"])

    def test_a_long_line_is_cut_at_white_space(self):
        self.assertEqual(self.check("x\nabc def  ghi jkl mno\ny z", 2),
                         ["x", "abc def", "ghi jkl", "mno", "y z"])

    def test_empty_lines(self):
        self.assertEqual(self.check("\n\na b\n\n\nc d\n\n", 2), ["a b", "c d"])

    def test_only_white_space(self):
        for text in ("", "  \n \t\n"):
            self.assertEqual(gliner.pieces(text, 5), [])

    def test_the_models_own_words_are_counted_and_no_word_is_cut(self):
        def split(line):  # every letter, digit or sign run is a word of the model
            return [(m.start(), m.end()) for m in re.finditer(r"[a-z0-9]+|[^a-z0-9\s]", line)]
        text = 'a b c\n{"k": "v@x.io"} d e\nf'
        got = gliner.pieces(text, 6, split)
        self.assertEqual([p for _, p in got], ["a b c", '{"k":', '"v@x.io"}', "d e\nf"])
        for offset, piece in got:
            self.assertEqual(text[offset:offset + len(piece)], piece)

    def test_a_word_longer_than_the_limit_is_kept_whole(self):
        def split(line):
            return [(i, i + 1) for i, c in enumerate(line) if not c.isspace()]
        self.assertEqual([p for _, p in gliner.pieces("ab abcdef g", 3, split)],
                         ["ab", "abcdef", "g"])


class Gliner(unittest.TestCase):
    def test_label_lists(self):
        labels = {name: (given, names) for name, _, given, names in gliner.DETECTORS}
        self.assertEqual({n: len(g) for n, (g, _) in labels.items()},
                         {"gliner-pii-small": 38, "gliner-pii-small-core": 20,
                          "gliner-nvidia": 55,
                          "gliner-nvidia-core": sum(kinds.KINDS[k] == "core"
                                                    for k in kinds.NEMOTRON.values()),
                          "gliner-gretel": 42, "gliner-gretel-core": 31})
        self.assertLessEqual(set(labels["gliner-gretel"][0]), set(kinds.GRETEL))
        for name, (given, names) in labels.items():
            self.assertLessEqual(set(names), set(given), name)
            self.assertEqual(len(given), len(set(given)), name)
        self.assertLessEqual(set(labels["gliner-pii-small-core"][0]),
                             set(labels["gliner-pii-small"][0]))
        # Asked for with "name", these two make the model drop given names.
        self.assertFalse({"first name", "last name"} & set(labels["gliner-pii-small"][0]))

    def test_overlapping_finds_are_asked_for_in_every_kind_of_call(self):
        for model in (NewModel, NewestModel, OldModel):
            with fake_gliner(model=model):
                make("gliner-pii-small").predict(["Ann went to Rome"])
            self.assertEqual(set(Model.flat), {False}, model.__name__)

    def test_offsets_move_back_to_the_document(self):
        text = "Ann went to Rome\nand then\nRome saw Ann again"
        with fake_gliner(max_len=8):
            got, empty = make("gliner-nvidia").predict([text, " \n "])
        self.assertEqual([(text[a:b], k) for a, b, k in got],
                         [("Ann", "name"), ("Rome", "detail"), ("Rome", "detail"),
                          ("Ann", "name")])
        self.assertEqual(empty, [])
        texts, labels, threshold = Model.calls[0]
        self.assertGreater(len(texts), 1)
        self.assertEqual((len(labels), threshold), (55, 0.3))

    def test_pieces_go_to_the_model_shortest_first(self):
        texts = ["Ann lives in Rome and likes it there", "Ann", "Rome and Ann"]
        with fake_gliner(max_len=100):
            got = make("gliner-nvidia").predict(texts)
        self.assertEqual([[(t[a:b], k) for a, b, k in r] for t, r in zip(texts, got)],
                         [[("Ann", "name"), ("Rome", "detail")], [("Ann", "name")],
                          [("Rome", "detail"), ("Ann", "name")]])
        self.assertEqual(Model.calls[0][0], sorted(texts, key=len))

    def test_older_library_is_called_in_batches(self):
        with fake_gliner(model=OldModel, max_len=2):
            got = make("gliner-nvidia").predict(["Ann\n" * 20])[0]
        self.assertEqual(len(got), 20)
        self.assertEqual(len(Model.calls), 3)

    def test_nothing_to_read_does_not_call_the_model(self):
        with fake_gliner():
            self.assertEqual(make("gliner-nvidia").predict(["", " "]), [[], []])
        self.assertEqual(Model.calls, [])

    def test_model_comes_from_the_local_folder_only(self):
        with fake_gliner(mps=True) as folder:
            detector = make("gliner-pii-small")
            self.assertEqual(Model.loaded, [])
            detector.load()
            detector.load()
        (path, options), = Model.loaded
        self.assertEqual(path, str(folder / "knowledgator-gliner-pii-small-v1.0"))
        self.assertTrue(options["local_files_only"])
        self.assertEqual(detector.model.device, "mps")

    def test_describe(self):
        with fake_gliner(max_len=100):
            got = make("gliner-pii-small-core").describe()
        self.assertEqual(got["size_bytes"], 5 + len('{"max_len": 100}'))
        for part in ("0.2.0", "2.5.0"):
            self.assertIn(part, got["version"])
        for part in ("cpu", "threshold 0.3", "20 labels", "overlapping finds kept",
                     "pieces of 60 white-space words"):
            self.assertIn(part, got["settings"])

    def test_the_models_splitter_sets_the_piece_size(self):
        text = "Ann , . ; : ! ? Rome"
        with fake_gliner(model=NewestModel, max_len=10):
            detector = make("gliner-pii-small")
            self.assertIn("pieces of 6 white-space words", detector.describe()["settings"])
            got = detector.predict([text])[0]
            self.assertIn("pieces of 9 model words", detector.describe()["settings"])
        self.assertEqual([text[a:b] for a, b, _ in got], ["Ann", "Rome"])
        self.assertEqual(Model.calls[0][0], ["Ann , . ; : ! ? Rome"])

    def test_unknown_max_len(self):
        with fake_gliner():
            self.assertEqual(make("gliner-nvidia").limit, 230)

    def test_missing_folder_names_the_model(self):
        with mock.patch.object(gliner, "MODELS", Path("/nowhere")):
            with self.assertRaisesRegex(sets.MissingData, "nvidia/gliner-PII"):
                make("gliner-nvidia")

    def test_missing_library(self):
        with fake_gliner(), mock.patch.dict(sys.modules, {"gliner": None}):
            with self.assertRaisesRegex(sets.MissingData, r"\.venv-bench"):
                make("gliner-nvidia")


NEW = ("tracer", "cobuildx-17m", "cobuildx-32m", "cobuildx-68m", "privacy-filter",
       "gliner2-fastino", "gliner-gretel")


class Windows(unittest.TestCase):
    OFFSETS = [(2 * i, 2 * i + 1) for i in range(10)]  # ten one-letter words

    def test_a_short_text_is_one_piece_that_keeps_all(self):
        self.assertEqual(local.windows(self.OFFSETS[:3], 4, 2), [(0, 5, 0, float("inf"))])
        self.assertEqual(local.windows([], 4, 2), [])

    def test_pieces_overlap_and_share_the_overlap_half_and_half(self):
        self.assertEqual(local.windows(self.OFFSETS, 4, 2),
                         [(0, 7, 0, 6), (4, 11, 6, 10), (8, 15, 10, 14),
                          (12, 19, 14, float("inf"))])

    def test_no_unit_is_left_out(self):
        for count in range(1, 20):
            offsets = [(2 * i, 2 * i + 1) for i in range(count)]
            for size, overlap in ((1, 0), (4, 1), (5, 3), (7, 0)):
                made = local.windows(offsets, size, overlap)
                for start, _ in offsets:
                    self.assertEqual(sum(a <= start < b and lo <= start < hi
                                         for a, b, lo, hi in made), 1, (count, size, overlap))

    def test_finds_go_back_to_the_text_and_once_only(self):
        text = "a b c d e f g h"
        found = []
        for window in local.windows([(2 * i, 2 * i + 1) for i in range(8)], 4, 2):
            piece = text[window[0]:window[1]]
            found += local.kept(window, [(i, i + 1, c) for i, c in enumerate(piece) if c != " "])
        self.assertEqual(found, [(2 * i, 2 * i + 1, c) for i, c in enumerate(text.split())])

    def test_the_overlap_must_be_smaller_than_the_piece(self):
        with self.assertRaises(ValueError):
            local.windows(self.OFFSETS, 4, 4)


TAGS = ["O", "B-x", "I-x", "E-x", "S-x", "B-y", "I-y", "E-y", "S-y"]


def row(**scores):
    """One token's scores: 0 for every tag but the ones given."""
    return [scores.get(tag.replace("-", "_"), 0.0) for tag in TAGS]


class Viterbi(unittest.TestCase):
    def test_only_whole_spans_come_out(self):
        scores = [row(B_x=5), row(I_y=5, I_x=4), row(O=5, E_x=4)]
        self.assertEqual(privacy_filter.viterbi(scores, TAGS), ["B-x", "I-x", "E-x"])

    def test_a_path_cannot_begin_or_end_inside(self):
        self.assertEqual(privacy_filter.viterbi([row(I_x=5, S_y=1)], TAGS), ["S-y"])
        self.assertEqual(privacy_filter.viterbi([row(B_x=5)], TAGS), ["O"])
        self.assertEqual(privacy_filter.viterbi([], TAGS), [])

    def test_the_biases_move_the_choice(self):
        scores = [row(O=1.0, S_x=0.5)]
        biases = {"transition_bias_background_to_start": 1.0}
        self.assertEqual(privacy_filter.viterbi(scores * 2, TAGS), ["O", "O"])
        self.assertEqual(privacy_filter.viterbi(scores * 2, TAGS, biases)[1], "S-x")

    def test_spans_have_no_white_space_at_their_ends(self):
        text = "Hi Ann Lee at x"
        offsets = [(0, 2), (2, 6), (6, 10), (10, 13), (13, 15)]
        got = privacy_filter.spans(text, offsets, ["O", "B-x", "E-x", "O", "S-y"])
        self.assertEqual([(text[a:b], label) for a, b, label in got], [("Ann Lee", "x"),
                                                                       ("x", "y")])


class Middles(unittest.TestCase):
    def test_every_token_is_kept_once_and_far_from_an_edge(self):
        for count in range(1, 40):
            made = privacy_filter.middles(count, 8, 4)
            self.assertEqual([i for _, _, a, b in made for i in range(a, b)], list(range(count)))
            for start, end, keep_from, keep_to in made:
                self.assertLessEqual(end - start, 8)
                if start:
                    self.assertGreaterEqual(keep_from - start, 2)
                if end < count:
                    self.assertGreaterEqual(end - keep_to, 2)


class LabelMaps(unittest.TestCase):
    def test_every_label_has_a_kind_of_the_benchmark(self):
        for table, count in ((kinds.TRACER, 9), (kinds.PRIVACY_FILTER, 8), (kinds.COBUILDX, 18),
                             (kinds.FASTINO, 42)):
            self.assertEqual(len(table), count)
            self.assertLessEqual(set(table.values()), set(kinds.KINDS))

    def test_core_rows_leave_out_the_optional_labels(self):
        def left_out(table):
            return {label for label, kind in table.items() if kinds.KINDS[kind] != "core"}
        self.assertEqual(left_out(kinds.TRACER), {"private_url", "private_date"})
        self.assertEqual(left_out(kinds.PRIVACY_FILTER), {"private_url", "private_date"})
        self.assertEqual(left_out(kinds.COBUILDX), {"URL"})
        self.assertEqual(len(left_out(kinds.FASTINO)), 9)


class Span:
    def __init__(self, start, end, label):
        self.start, self.end, self.label = start, end, label


class TracerModel:
    """Finds "Ann" as a person and "x.io" as a web address; reads at most PIECE words."""
    asked: list = []

    def to(self, device):
        return self

    def eval(self):
        return self

    def predict(self, text):
        TracerModel.asked.append(text)
        return [Span(m.start(), m.end(), "private_person" if m[0] == "Ann" else "private_url")
                for m in re.finditer(r"Ann|x\.io", text)], 0.5


def words(text, **options):
    return {"offset_mapping": [m.span() for m in re.finditer(r"\S+", text)]}


@contextlib.contextmanager
def fake_local(folder_name, mps=False, **modules):
    """Stand-in libraries and one model folder of 5 bytes."""
    torch = module("torch", float32="float32", backends=types.SimpleNamespace(
        mps=types.SimpleNamespace(is_available=lambda: mps)))
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / folder_name).mkdir()
        (Path(folder) / folder_name / "weights").write_bytes(b"12345")
        with mock.patch.object(local, "MODELS", Path(folder)), \
                mock.patch.dict(sys.modules, {"torch": torch, **modules}), \
                mock.patch.dict("os.environ"), \
                mock.patch("importlib.metadata.version", lambda name: "9.9"):
            yield Path(folder) / folder_name


def fake_tracer():
    loaded = []

    def auto(path, **options):
        loaded.append(options)
        return TracerModel()

    transformers = module(
        "transformers", AutoModel=types.SimpleNamespace(from_pretrained=auto),
        AutoTokenizer=types.SimpleNamespace(from_pretrained=lambda path, **options: words))
    return fake_local("perplexity-pii-tracer", transformers=transformers), loaded


class Local(unittest.TestCase):
    def test_a_long_text_goes_in_pieces_and_offsets_move_back(self):
        TracerModel.asked = []
        text = " ".join(["word"] * 3999 + ["Ann", "x.io"] + ["word"] * 4000 + ["Ann"])
        fake, loaded = fake_tracer()
        with fake:
            detector = make("tracer")
            self.assertEqual(loaded, [])
            got, empty = detector.predict([text, " \n "])
        self.assertEqual([(text[a:b], k) for a, b, k in got],
                         [("Ann", "name"), ("x.io", "detail"), ("Ann", "name")])
        self.assertEqual(empty, [])
        self.assertEqual([len(piece.split()) for piece in TracerModel.asked],
                         [4000, 4000, 514])
        self.assertTrue(loaded[0]["local_files_only"])
        self.assertEqual(loaded[0]["dtype"], "float32")

    def test_the_core_row_drops_the_other_finds(self):
        fake, _ = fake_tracer()
        with fake:
            got = make("tracer-core").predict(["Ann x.io"])
            described = make("tracer-core").describe()
        self.assertEqual(got, [[(0, 3, "name")]])
        self.assertIn("cpu; 7 of 9 labels", described["settings"])
        self.assertEqual(described["size_bytes"], 5)

    def test_missing_folders_and_libraries(self):
        with mock.patch.object(local, "MODELS", Path("/nowhere")):
            for name, model in (("tracer", "PII-Tracer"), ("cobuildx-32m", "32M"),
                                ("privacy-filter", "openai/privacy-filter"),
                                ("gliner2-fastino", "fastino/")):
                with self.assertRaisesRegex(sets.MissingData, model):
                    make(name)
        with fake_local("fastino-gliner2-pii", transformers=module("transformers"),
                        gliner2=None):
            with self.assertRaisesRegex(sets.MissingData, "gliner2 is not installed"):
                make("gliner2-fastino")

    def test_fastino_asks_for_the_labels_of_its_row(self):
        asked = []

        class GLiNER2:
            @classmethod
            def from_pretrained(cls, path, **options):
                asked.append(options)
                return cls()

            def to(self, device):
                return self

            def eval(self):
                return self

            def extract_entities_long(self, text, labels, **options):
                asked.append((labels, options["threshold"], options["chunk_size"],
                              options["chunk_overlap"]))
                return {"entities": {"person": [{"start": 0, "end": 3}],
                                     "city": [{"start": 4, "end": 8}] if "city" in labels
                                     else []}}

        with fake_local("fastino-gliner2-pii", transformers=module("transformers"),
                        gliner2=module("gliner2", GLiNER2=GLiNER2)):
            every = make("gliner2-fastino").predict(["Ann Rome"])
            core = make("gliner2-fastino-core").predict(["Ann Rome"])
        self.assertEqual(every, [[(0, 3, "name"), (4, 8, "detail")]])
        self.assertEqual(core, [[(0, 3, "name")]])
        self.assertEqual(asked[0], {"local_files_only": True})
        self.assertEqual((len(asked[1][0]), asked[1][1:]), (42, (0.5, 384, 64)))
        self.assertEqual(len(asked[3][0]), 33)

    def test_some_models_are_kept_off_the_apple_gpu(self):
        with fake_local("fastino-gliner2-pii", mps=True, transformers=module("transformers"),
                        gliner2=module("gliner2")):
            self.assertTrue(make("gliner2-fastino").describe()["settings"].startswith("cpu;"))
        with fake_local("perplexity-pii-tracer", mps=True, transformers=module("transformers")):
            self.assertTrue(make("tracer").describe()["settings"].startswith("mps;"))

    def test_cobuildx_gives_the_rotary_embedding_the_argument_it_lacks(self):
        class Rotary:
            def __init__(self, config):
                self.config = config

        backbone = types.SimpleNamespace(rotary_emb=Rotary("c"))
        auto = types.SimpleNamespace(from_config=lambda config: backbone)
        loaded = module("pii", AutoModel=auto)
        cobuildx._accept_device(loaded)
        got = loaded.AutoModel.from_config("c").rotary_emb
        self.assertEqual(type(got)("d", device="cpu").config, "d")
        self.assertIs(auto.from_config("c"), backbone)  # the library's own is left as it was

    def test_cobuildx_loads_the_folder_s_pii_by_path(self):
        source = """AutoModel = None
class PIIExtractor:
    def __init__(self, path, device):
        self.device = device
    def extract(self, text):
        return [{"label": "PERSON", "start": 0, "end": 3},
                {"label": "URL", "start": 4, "end": 8}]
"""
        with fake_local("cobuildx-pii-17m", transformers=module("transformers"),
                        safetensors=module("safetensors")) as folder:
            (folder / "pii.py").write_text(source, encoding="utf-8")
            before = list(sys.path)
            every = make("cobuildx-17m").predict(["Ann x.io"])
            core = make("cobuildx-17m-core").predict(["Ann x.io"])
            self.assertEqual(sys.path, before)
        self.assertEqual(every, [[(0, 3, "name"), (4, 8, "detail")]])
        self.assertEqual(core, [[(0, 3, "name")]])


class Gretel(unittest.TestCase):
    @contextlib.contextmanager
    def fake(self):
        tokenizer = types.SimpleNamespace(from_pretrained=lambda path, **options: (path, options))
        with fake_gliner(model=NewestModel, max_len=10) as folder:
            for name in ("gretel-gliner-bi-large", "baai-bge-base-en-v1.5-tokenizer"):
                (folder / name).mkdir()
                (folder / name / "weights").write_bytes(b"12345")
            (folder / "gretel-gliner-bi-large" / "gliner_config.json").write_text(
                '{"max_len": 100}', encoding="utf-8")
            with mock.patch.dict(sys.modules, {
                    "transformers": module("transformers", AutoTokenizer=tokenizer)}):
                yield folder

    def test_the_card_s_threshold_the_local_tokenizer_and_pieces_with_overlap(self):
        text = " ".join(["Ann"] + ["w"] * 120 + ["Rome"])
        with self.fake() as folder:
            detector = make("gliner-gretel")
            got = detector.predict([text])[0]
            described = detector.describe()
        self.assertEqual([text[a:b] for a, b, _ in got], ["Ann", "Rome"])
        self.assertEqual({call[2] for call in Model.calls}, {0.7})
        self.assertGreater(len(Model.calls[0][0]), 1)
        (_, options), = Model.loaded
        self.assertTrue(options["local_files_only"] and options["strict"])
        self.assertEqual(options["labels_tokenizer"],
                         (str(folder / "baai-bge-base-en-v1.5-tokenizer"),
                          {"local_files_only": True}))
        for part in ("threshold 0.7", "42 labels", "with 64 in common"):
            self.assertIn(part, described["settings"])

    def test_the_other_models_keep_their_settings(self):
        with fake_gliner():
            detector = make("gliner-nvidia")
        self.assertEqual((detector.threshold, detector.overlap, detector.labels_tokenizer),
                         (0.3, 0, None))

    def test_a_missing_tokenizer_is_said(self):
        with fake_gliner() as folder:
            (folder / "gretel-gliner-bi-large").mkdir()
            with self.assertRaisesRegex(sets.MissingData, "label encoder"):
                make("gliner-gretel")


class Registry(unittest.TestCase):
    def test_the_seven_models_are_listed_with_their_core_rows(self):
        names = [n for name in NEW for n in (name, f"{name}-core")]
        self.assertLessEqual(set(names), set(DETECTORS))
        with mock.patch.object(local, "MODELS", Path("/nowhere")), \
                mock.patch.object(gliner, "MODELS", Path("/nowhere")), \
                mock.patch.dict(sys.modules, {"presidio_analyzer": None}), \
                mock.patch.object(run.sets, "SETS", {}):
            listed = run.listing()
        for name in names:
            self.assertRegex(listed, rf"{name}\s+missing: ")

    def test_six_detectors_are_listed_as_missing(self):
        self.assertLessEqual(set(SIX), set(DETECTORS))
        with mock.patch.dict(sys.modules, {"presidio_analyzer": None}), \
                mock.patch.object(gliner, "MODELS", Path("/nowhere")), \
                mock.patch.object(run.sets, "SETS", {}):
            listed = run.listing()
        for name in SIX:
            self.assertRegex(listed, rf"{name}\s+missing: ")


class Stub:
    def describe(self):
        return {"version": "1", "settings": "s", "files": [], "size_bytes": 0}

    def predict(self, texts):
        return [[(0, 3, "name")] for _ in texts]


def two_documents():
    docs = sets.Docs()
    docs.add("a", "Ann here", [Detail(0, 3, "name")])
    docs.add("b", "Bob here", [Detail(0, 3, "name")])
    return docs


class Limit(unittest.TestCase):
    def test_a_smoke_test_is_partial_and_keeps_the_full_file(self):
        with tempfile.TemporaryDirectory() as folder, \
                mock.patch.object(run, "OUT", Path(folder)), \
                mock.patch.object(run, "make", lambda name: Stub()), \
                mock.patch.object(sets, "load", lambda set_id: two_documents()):
            full = run.predict("presidio", "docs-gretel")
            part = run.predict("presidio", "docs-gretel", limit=1)
            self.assertNotEqual(full, part)
            saved = json.loads(part.read_text())
            self.assertEqual((saved["partial"], saved["documents"]), (True, 1))
            self.assertNotIn("partial", json.loads(full.read_text()))
            scored = json.loads(run.score(part).read_text())
            self.assertEqual((scored["partial"], scored["scores"]["core"]), (True, 1))
            self.assertEqual(run._files("pred", set_id="docs-gretel"), [full, part])
            with contextlib.redirect_stdout(None):
                run.main(["predict", "--detector", "presidio", "--set", "docs-gretel",
                          "--limit", "1"])
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                run.main(["predict", "--detector", "presidio", "--set", "docs-gretel",
                          "--limit", "0"])

    def test_a_prediction_of_older_texts_is_skipped_and_its_old_score_removed(self):
        docs = two_documents()
        with tempfile.TemporaryDirectory() as folder, \
                mock.patch.object(run, "OUT", Path(folder)), \
                mock.patch.object(run, "make", lambda name: Stub()), \
                mock.patch.object(sets, "load", lambda set_id: docs):
            old = run.score(run.predict("presidio", "docs-gretel"))
            fresh = run.predict("presidio-core", "docs-gretel")
            self.assertTrue(old.is_file())
            docs[0] = type(docs[0])(docs[0].id, docs[0].text + " more", docs[0].details)
            run.predict("presidio-core", "docs-gretel")
            errors = io.StringIO()
            with self.assertRaises(SystemExit) as stop, contextlib.redirect_stderr(errors), \
                    contextlib.redirect_stdout(io.StringIO()) as printed:
                run.main(["score"])
            self.assertEqual(stop.exception.code, 1)
            self.assertIn("predict again", errors.getvalue())
            self.assertFalse(old.is_file())
            self.assertIn(str(Path(folder) / "scores" / "presidio-core" / fresh.name),
                          printed.getvalue())


def result(detector, set_id, **extra):
    docs = two_documents()
    scores = score_set(docs, Stub().predict([d.text for d in docs]))
    return {"detector_name": detector, "set": set_id, "detector": Stub().describe(),
            "documents": 2, "seconds": 1.0, "machine": "m", "notes": {}, "scores": scores,
            **extra}


class Report(unittest.TestCase):
    def test_partial_files_are_left_out(self):
        text = report.render([result("pii-font", "docs-gretel"),
                              result("presidio", "docs-gretel", partial=True)])
        self.assertNotIn("presidio", text)

    def test_the_reference_is_not_in_the_headline(self):
        text = report.render([result("pii-font", "docs-gretel"),
                              result("pii-font-reference", "docs-gretel")])
        headline, rest = text.split("## docs-gretel")
        self.assertNotIn("| pii-font-reference |", headline)
        self.assertIn("| pii-font-reference |", rest)

    def test_each_set_says_who_saw_it(self):
        names = ("pii-font", "gliner-nvidia", "gliner-nvidia-core", "presidio")
        text = report.render([result(d, s) for d in names
                              for s in ("docs-nemotron-us", "support-presidio")])
        lines = {s.split("\n")[0]: next(l for l in s.split("\n") if l.startswith("Seen in"))
                 for s in text.split("\n## ")[1:] if "Seen in" in s}
        self.assertIn("gliner-nvidia, gliner-nvidia-core: trained on this corpus",
                      lines["docs-nemotron-us"])
        self.assertIn("pii-font: not trained on this test part", lines["docs-nemotron-us"])
        self.assertIn("presidio: not known", lines["docs-nemotron-us"])
        self.assertIn("presidio: its makers' own evaluation set", lines["support-presidio"])
        self.assertIn("gliner-nvidia, gliner-nvidia-core: not known", lines["support-presidio"])

    def test_the_formats_set_says_what_was_tuned_on_which_half(self):
        names = ("pii-font", "gliner-pii-small", "presidio", "cloaked-sans-pii")
        test, dev = (seen.note(s, names) for s in ("formats-us-ca", "formats-us-ca-dev"))
        self.assertIn("pii-font: never saw this half; tuned on the development half; trained "
                      "with the public name lists", test)
        self.assertIn("pii-font: tuned on this half", dev)
        self.assertIn("gliner-pii-small: not known; its labels were chosen on the development "
                      "half", test)
        self.assertIn("presidio: not known; its makers wrote the templates of some items", test)
        self.assertIn("cloaked-sans-pii: not known.", test)

    def test_reading_wrong_marks_of_a_test_part_is_said(self):
        for set_id in ("docs-gretel", "docs-nemotron-us"):
            self.assertIn("read scores on it, and a few of its wrong marks",
                          seen.note(set_id, ["pii-font"]))
        self.assertIn("pii-font: not trained on this test part; its makers read scores on it "
                      "while choosing", seen.note("posts-btc", ["pii-font"]))

    def test_the_development_half_is_not_in_the_headline_means(self):
        dev = result("pii-font", "formats-us-ca-dev")
        dev["scores"].update(hidden=0, right=0, false=5)
        text = report.render([result("pii-font", "docs-gretel"),
                              result("pii-font", "formats-us-ca"), dev])
        headline = text.split("## Headline")[1].split("\n## ")[0]
        self.assertIn("| (100.0, 2 sets) | (100.0, 2 sets) |", headline)
        under = headline.split("|\n\n")[1].split("\n\n")[0]
        self.assertEqual(under, "The headline means average these sets, each detector over those "
                                "it has run on: docs-gretel, formats-us-ca.")
        self.assertNotIn("formats-us-ca-dev", text)


class ExtraSets(unittest.TestCase):
    def found(self):
        extra = result("pii-font", "forms-hyperbots")
        extra["scores"].update(hidden=0, right=0, false=5)
        extra["scores"]["splits"] = {"doc_type": {"payslip": tally(2, 1)}}
        redaction = result("pii-font", "docs-redactionbench-business")
        redaction["scores"]["splits"] = {"category": {"logs": tally(2, 1)},
                                         "source": {"real": tally(2, 2)}}
        return [result("pii-font", "docs-gretel"), redaction, extra,
                result("presidio", "mixed-openpii-en")]

    def test_extra_sets_have_their_own_section_outside_the_headline(self):
        text = report.render(self.found())
        headline = text.split("## Headline")[1].split("\n## ")[0]
        self.assertIn("| docs-gretel | docs-redactionbench-business | mean F1 |", headline)
        self.assertIn("it has run on: docs-gretel, docs-redactionbench-business.", headline)
        self.assertIn("| (100.0, 2 sets) | (100.0, 2 sets) |", headline)
        for absent in ("forms-hyperbots", "mixed-openpii-en", "| presidio |"):
            self.assertNotIn(absent, headline)
        main, extra = text.split("\n## Extra sets\n")
        extra = extra.split("\n## Size and speed")[0]
        for set_id in ("forms-hyperbots", "mixed-openpii-en"):
            self.assertNotIn(f"# {set_id}", main)
            self.assertIn(f"\n### {set_id}\n", extra)
        self.assertIn("not part of the headline", extra)
        self.assertIn("Per kind,", extra)
        self.assertIn("By document type, % fully hidden:", extra)
        self.assertIn("| payslip | 2 | 50.0 |", extra)
        self.assertIn("By category, % fully hidden:", main)
        self.assertIn("By real or synthetic document, % fully hidden:", main)

    def test_extra_sets_alone_make_no_headline(self):
        text = report.render([result("pii-font", "forms-hyperbots")])
        self.assertNotIn("## Headline", text)
        self.assertIn("### forms-hyperbots", text)

    def test_no_extra_section_without_extra_scores(self):
        self.assertNotIn("Extra sets", report.render([result("pii-font", "docs-gretel")]))

    def test_what_was_seen_of_the_new_sets(self):
        names = ("pii-font", "pii-font@80", "gliner-nvidia", "presidio")
        for set_id in ("forms-hyperbots", "mixed-openpii-en"):
            self.assertEqual(seen.note(set_id, names),
                             "Seen in training. pii-font, pii-font@80: not used in training or tuning; its "
                             "makers read its scores; "
                             "gliner-nvidia, presidio: not known.")


def tally(count, hidden):
    return {"count": count, "hidden": hidden, "part": 0, "missed": count - hidden}


def split_result(detector, hidden):
    made = result(detector, "formats-us-ca")
    made["scores"]["splits"] = {
        "way": {"sentence": tally(40, hidden), "no_label": tally(4, 1)},
        "names": {"US rare": tally(20, hidden), "CA french": tally(8, 2)},
        "sub": {"sin": tally(10, hidden // 4), "pin": tally(9, 9), "card": tally(20, 5)}}
    return made


GENERAL = ("posts-wnut17", "posts-btc", "wiki-fewnerd")


def missed(detector, set_id):
    made = result(detector, set_id)
    made["scores"].update(hidden=0, right=0, false=5)
    return made


class GeneralSets(unittest.TestCase):
    def test_a_general_set_is_no_column_of_the_headline_and_not_in_its_mean(self):
        headline_sets = [s for s, info in report.sets.SETS.items()
                         if info.scope == "headline" and s not in report._SKIP]
        text = report.render([*[result("pii-font", s) for s in headline_sets],
                              missed("pii-font", "posts-btc")])
        headline = text.split("## Headline")[1].split("\n## ")[0]
        self.assertTrue(headline.startswith(": F1 by set, business and legal documents\n"))
        self.assertNotIn("posts-btc", headline)
        self.assertIn("| 100.0 | 100.0 | 0.0 |", headline)
        self.assertNotIn("sets)", headline)

    def test_the_general_section_has_its_own_table_and_mean(self):
        text = report.render([result("pii-font", "docs-gretel"),
                              result("pii-font", "forms-hyperbots"),
                              result("pii-font", "posts-wnut17"),
                              missed("pii-font", "posts-btc"),
                              result("pii-font", "wiki-fewnerd"),
                              result("pii-font-reference", "posts-btc"),
                              result("presidio", "posts-btc")])
        title = "\n## General text: posts and Wikipedia\n"
        self.assertLess(text.index("\n## docs-gretel"), text.index(title))
        self.assertLess(text.index(title), text.index("\n## Extra sets\n"))
        main, general = text.split(title)
        general = general.split("\n## Extra sets\n")[0]
        for set_id in GENERAL:
            self.assertNotIn(set_id, main)
            self.assertIn(f"\n### {set_id}\n", general)
        self.assertIn("they do not count in the headline", general)
        table = general.split("\n###")[0]
        self.assertIn("| detector | posts-wnut17 | posts-btc | wiki-fewnerd | mean F1 | "
                      "mean recall | mean false marks / 1,000 words |", table)
        self.assertRegex(table, r"\| pii-font \| 100\.0 \| 0\.0 \| 100\.0 \| 66\.7 \| 66\.7 \|")
        self.assertIn("| presidio | - | 100.0 | - | (100.0, 1 sets) | (100.0, 1 sets) |", table)
        self.assertNotIn("pii-font-reference", table)

    def test_no_general_section_without_general_scores(self):
        self.assertNotIn("General text", report.render([result("pii-font", "docs-gretel")]))

    def test_the_need_for_masking_has_its_table(self):
        made = result("pii-font", "court-tab")
        made["scores"]["splits"] = {"identifier": {"direct identifier": tally(4, 3),
                                                   "no need to mask": tally(2, 1)}}
        text = report.render([made])
        self.assertIn("By the annotators' need for masking, % fully hidden:", text)
        self.assertIn("| need for masking | details | pii-font |", text)
        self.assertIn("| direct identifier | 4 | 75.0 |", text)
        self.assertIn("| no need to mask | 2 | 50.0 |", text)


class LookalikeTable(unittest.TestCase):
    def test_marked_cells_and_columns_are_given_per_detector(self):
        made = split_result("pii-font", 1)
        made["set"] = "lookalikes-pretendata"
        made["scores"]["splits"] = {"column": {"ssn": tally(20, 19)}}
        made["scores"]["lookalikes"] = {"skuCode": {"count": 40, "marked": 3},
                                        "orderNumber": {"count": 60, "marked": 0}}
        text = report.render([made])
        self.assertIn("By column, % fully hidden:", text)
        self.assertIn("| ssn | 20 | 95.0 |", text)
        self.assertIn("Look-alike cells that were marked:", text)
        self.assertIn("| orderNumber | 60 | 0 (0.0%) |", text)
        self.assertIn("| skuCode | 40 | 3 (7.5%) |", text)
        self.assertIn("| all | 100 | 3 (3.0%) |", text)

    def test_a_set_without_them_has_no_such_table(self):
        self.assertNotIn("Look-alike cells", report.render([split_result("pii-font", 1)]))


class Scope(unittest.TestCase):
    def found(self):
        made = [result("pii-font", s) for s in ("docs-gretel", "docs-redactionbench",
                                                "docs-redactionbench-business",
                                                "tech-redactionbench")]
        for one, seconds in zip(made, (1.0, 2.0, None, None)):
            one["seconds"] = seconds
            one["scores"]["words"] = 100
        return made

    def test_the_whole_set_is_left_to_its_parts(self):
        text = report.render(self.found())
        headline = text.split("## Headline")[1].split("\n## ")[0]
        self.assertIn("| docs-gretel | docs-redactionbench-business | mean F1 |", headline)
        self.assertNotRegex(text, r"docs-redactionbench(?!-business)")
        main, outside = text.split("\n## Outside the font's scope\n")
        outside = outside.split("\n## Size and speed")[0]
        self.assertNotIn("tech-redactionbench", main)
        self.assertIn("\n### tech-redactionbench\n", outside)
        self.assertIn("do not count in the headline", outside)
        self.assertIn("Per kind,", outside)

    def test_speed_counts_only_what_was_timed(self):
        cost = report.render(self.found()).split("## Size and speed")[1]
        self.assertIn("| 67 |", cost)  # 200 words in 3 seconds

    def test_a_part_alone_has_no_speed(self):
        only = self.found()[2:3]
        cost = report.render(only).split("## Size and speed")[1]
        self.assertIn("| not measured |", cost)

    def test_the_outside_section_comes_after_the_extra_sets(self):
        text = report.render([*self.found(), result("pii-font", "forms-hyperbots")])
        self.assertLess(text.index("## Extra sets"), text.index("## Outside the font's scope"))

    def test_what_the_font_s_makers_saw_of_each_part(self):
        names = ("pii-font", "pii-font-reference", "presidio")
        scores = "not used in training or tuning; its makers read its scores"
        marks = (scores + " and the shapes, not the text, of its wrong marks, which led to one "
                 "rule (`pam_`)")
        rules = "three rules (toll-free numbers, the last four digits, card expiry)"
        business = ("not used in training; its makers read its scores, and counts of its misses "
                    "and wrong marks by kind of rule and by shape, never their text, and built "
                    f"{rules} because of those counts")
        whole = ("not used in training; its makers read its scores, the shapes, not the text, of "
                 "the wrong marks of its technical part, which led to one rule (`pam_`), and "
                 "counts of the misses and wrong marks of its business part by kind of rule and "
                 f"by shape, which led to {rules}")
        for set_id, ours in (("docs-redactionbench-business", business),
                             ("tech-redactionbench", marks), ("docs-redactionbench", whole)):
            self.assertEqual(seen.note(set_id, names),
                             f"Seen in training. pii-font, pii-font-reference: {ours}; "
                             "presidio: not known.")


WHOLE, BUSINESS, TECH = ("docs-redactionbench", "docs-redactionbench-business",
                         "tech-redactionbench")


def made_up_parent():
    """Four made-up documents of the whole set, two of each part, with their categories."""
    docs = sets.Docs()
    for number, category in enumerate(("logs", "legal", "code", "emails")):
        text = f"Ann Lee {number} ref 123 Rome"
        docs.add(f"d{number}", text, [Detail(0, 7, "name"), Detail(18, 22, "place")])
        docs.meta[f"d{number}"] = category
    return docs


class Cut(unittest.TestCase):
    """A part's predictions are cut out of the parent's saved ones."""

    RANGES = [[[0, 7, "name"]], [[0, 3, "name"], [14, 17, None]], [[18, 22, "detail"]], []]

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name)
        whole = sets.Set("made up", "none", False, made_up_parent, "whole")
        for patch in (mock.patch.object(run, "OUT", self.out),
                      mock.patch.dict(sets.SETS, {WHOLE: whole}),
                      mock.patch.object(run, "make", side_effect=AssertionError("a tool ran"))):
            patch.start()
            self.addCleanup(patch.stop)

    def path(self, set_id, kind="pred"):
        return self.out / kind / "presidio" / f"{set_id}.json"

    def save_parent(self, ranges=RANGES):
        texts = [d.text for d in made_up_parent()]
        run._write(self.path(WHOLE), {
            "detector_name": "presidio", "detector": {"version": "1"}, "set": WHOLE,
            "documents": 4, "texts_sha256": run.digest(texts), "seconds": 5.0, "machine": "m",
            "words": 20, "ranges": ranges})

    def command(self, *arguments):
        with contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()) as error:
            try:
                run.main(list(arguments))
            except SystemExit as stopped:
                return stopped.code, error.getvalue()
        return 0, error.getvalue()

    def read(self, set_id, kind="pred"):
        return json.loads(self.path(set_id, kind).read_text())

    def test_predict_on_a_part_cuts_the_parent(self):
        self.save_parent()
        run.predict("presidio", BUSINESS)
        cut = self.read(BUSINESS)
        self.assertEqual(cut["ranges"], [self.RANGES[1], self.RANGES[3]])
        self.assertEqual((cut["set"], cut["documents"], cut["words"], cut["seconds"]),
                         (BUSINESS, 2, 12, None))
        texts = [d.text for d in sets.load(BUSINESS)]
        self.assertEqual(cut["texts_sha256"], run.digest(texts))
        self.assertIn(WHOLE, cut["note"])
        self.assertEqual(cut["detector"], {"version": "1"})

    def test_a_parent_that_was_not_predicted_is_said(self):
        code, error = self.command("predict", "--detector", "presidio", "--set", TECH)
        self.assertEqual(code, 1)
        self.assertRegex(error, f"predict presidio on {WHOLE}")

    def test_a_part_cannot_be_predicted_in_part(self):
        self.save_parent()
        code, error = self.command("predict", "--detector", "presidio", "--set", TECH,
                                   "--limit", "1")
        self.assertEqual(code, 2)

    def test_score_cuts_and_the_parts_add_up_to_the_whole(self):
        self.save_parent()
        self.assertEqual(self.command("score")[0], 0)
        whole, business, tech = (self.read(s, "scores")["scores"]
                                 for s in (WHOLE, BUSINESS, TECH))
        for key in ("core", "hidden", "part", "missed", "right", "ignored", "false"):
            self.assertEqual(business[key] + tech[key], whole[key], key)
        self.assertEqual((whole["core"], whole["hidden"], whole["false"]), (4, 1, 1))

    def test_score_renews_a_cut_only_when_the_parent_is_newer(self):
        self.save_parent()
        self.command("score")
        self.save_parent([[], [], [], []])
        os.utime(self.path(TECH), (1000, 1000))  # older than the parent
        later = self.path(WHOLE).stat().st_mtime + 60
        os.utime(self.path(BUSINESS), (later, later))
        self.command("score")
        self.assertEqual(self.read(TECH)["ranges"], [[], []])
        self.assertEqual(self.read(BUSINESS)["ranges"], [self.RANGES[1], self.RANGES[3]])

    def test_a_parent_of_other_texts_gives_no_cut_and_no_old_score(self):
        self.save_parent()
        self.command("score")
        saved = self.read(WHOLE)
        run._write(self.path(WHOLE), {**saved, "texts_sha256": "other"})
        os.utime(self.path(TECH), (1000, 1000))
        code, error = self.command("score", "--set", TECH)
        self.assertEqual(code, 1)
        self.assertIn("predict again", error)
        self.assertFalse(self.path(TECH, "scores").exists())


class SplitTables(unittest.TestCase):
    def test_three_tables_follow_the_kind_table(self):
        old = result("presidio", "formats-us-ca")
        del old["scores"]["splits"]
        text = report.render([split_result("pii-font", 20), old])
        section = text.split("## formats-us-ca")[1].split("\n## ")[0]
        kind, after = section.split("Per kind,")[1].split("By way of writing")
        way, after = after.split("Names by how the person was drawn")
        names, sub = after.split("By sub-kind")
        head = "| {} | details | pii-font | presidio |\n| --- | --- | --- | --- |\n"
        self.assertIn(head.format("way of writing") + "| no_label | 4 | 25.0 | - |\n"
                      "| sentence | 40 | 50.0 | - |", way)
        self.assertIn(head.format("names") + "| CA french | 8 | 25.0 | - |\n"
                      "| US rare | 20 | 100.0 | - |", names)
        self.assertIn(head.format("sub-kind") + "| card | 20 | 25.0 | - |\n"
                      "| sin | 10 | 50.0 | - |\n\n"
                      "Sub-kinds with fewer than 10 details are left out.", sub)
        self.assertNotIn("| pin |", sub)

    def test_a_set_without_splits_has_no_split_tables(self):
        old = result("presidio", "docs-gretel")
        del old["scores"]["splits"]
        text = report.render([result("pii-font", "docs-gretel"), old])
        for title in ("By way of writing", "Names by how", "By sub-kind"):
            self.assertNotIn(title, text)


if __name__ == "__main__":
    unittest.main()
