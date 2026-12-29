"""The sets of section 4 of docs/BENCHMARK.md, read from the files on disk.

The files are downloaded data: they are only parsed.
"""
import ast
import html
import json
import random
import re
import zipfile
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from bench import kinds
from bench.kinds import KINDS
from bench.score import Detail, Doc, merge_names

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
WNUT = DATA / "wnut17" / "emerging.test.annotated"
BTC = DATA / "broad-twitter-corpus" / "test" / "f.conll"
NEMOTRON = DATA / "nemotron-pii" / "test-00000-of-00001.parquet"
GRETEL = DATA / "gretel-pii-en" / "test-00000-of-00001.parquet"
PRESIDIO = DATA / "presidio-research" / "synth_dataset_v2.json"
FEWNERD = DATA / "few-nerd" / "supervised-test.parquet"
FORMATS = ROOT / "bench" / "data" / "formats-us-ca"
REDACTIONBENCH = DATA / "redactionbench" / "test.parquet"
HYPERBOTS = DATA / "hyperbots-pii-redaction" / "metadata.jsonl"
OPENPII = DATA / "openpii-mini-10k"
CANPII = DATA / "canpii-corpus" / "corpus.jsonl"
PRETENDATA = DATA / "pretendata"
PRETENDATA_PACKS = ("email", "ticket", "chat", "clinical", "log", "prompt")
ENRON = DATA / "enron-names"
ENRON_ARCHIVES = (("meetings", "EnronMeetings-Minorthird.zip"),
                  ("random", "EnronRandom-Minorthird.zip"))
TAB_TRAIN = DATA / "tab-train" / "echr_train.zip"
TAB_TEST = DATA / "tab-test" / "echr_test.zip"
# The shape of an e-mail address in bench/score.py.
_ADDRESS = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
SAMPLE_SEED = 2026


class MissingData(Exception):
    """The files of a set or a detector are not there."""


class Docs(list):
    """The documents of one set; `notes` says what the loader could not use."""

    def __init__(self):
        super().__init__()
        self.notes = {"unmapped": Counter()}
        self.meta: dict[str, str] = {}  # per document id, what a part of the set is picked by

    def add(self, doc_id: str, text: str, details: list[Detail]) -> None:
        self.append(Doc(doc_id, text, merge_names(text, details)))

    def kind(self, labels: dict[str, str], label: str) -> str:
        """The kind of a source's label; unknown labels are `other` and are counted."""
        if label not in labels:
            self.notes["unmapped"][label] += 1
        return labels.get(label, "other")


def _need(path: Path, download: str) -> Path:
    if not path.is_file():
        raise MissingData(f"{path} is not there; {download}")
    return path


def _sample(count: int, size: int) -> list[int]:
    """A fixed sample of the places 0..count-1, in order."""
    return sorted(random.Random(SAMPLE_SEED).sample(range(count), min(size, count)))


# -- token files ----------------------------------------------------------------

# Copied from train/sources.py: the benchmark works without the training code.
_NO_SPACE_BEFORE = re.compile(r"^([.,!?;:%)\]}]+|…|'(s|m|re|ll|ve|d)|n't|’(s|m|re|ll|ve|d))$", re.I)
_NO_SPACE_AFTER = {"(", "[", "{", "$"}


def join_tokens(tokens: list[tuple[str, str]], glued=frozenset()) -> tuple[str, list[list]]:
    """(token, BIO tag) pairs back to text, with one [start, end, type] per entity.

    No space follows a token in `glued`.
    """
    text, spans, open_quote, glue = "", [], False, True
    for token, tag in tokens:
        token = html.unescape(token)
        closing = token == '"' and open_quote
        if not (glue or closing or _NO_SPACE_BEFORE.match(token)):
            text += " "
        start = len(text)
        text += token
        glue = token in _NO_SPACE_AFTER or token in glued or (token == '"' and not open_quote)
        if token == '"':
            open_quote = not open_quote
        if tag == "O":
            continue
        entity = tag[2:]
        if tag[0] == "I" and spans and spans[-1][2] == entity:
            spans[-1][1] = len(text)
        else:
            spans.append([start, len(text), entity])
    return text, spans


def _blocks(path: Path, pick):
    """The posts of a CoNLL file as lists of (token, tag); pick: a line -> pair or None."""
    for block in re.split(r"\n\s*\n", path.read_text(encoding="utf-8")):
        tokens = [pair for pair in (pick(line) for line in block.splitlines()) if pair]
        if tokens:
            yield tokens


def _wnut_line(line: str):
    return tuple(line.split("\t")[:2]) if "\t" in line.strip() else None


def _btc_line(line: str):
    fields = line.split("\t")
    if len(fields) < 2 or not fields[0]:
        return None
    return fields[0], fields[-1].strip()


def _posts(set_id: str, path: Path, pick, labels, is_handle=None, glued=frozenset()) -> Docs:
    docs = Docs()
    for number, tokens in enumerate(_blocks(path, pick)):
        text, spans = join_tokens(tokens, glued)
        details = []
        for start, end, entity in spans:
            kind = docs.kind(labels, entity)
            if kind == "name" and is_handle and is_handle(text, start):
                kind = "other"
            details.append(Detail(start, end, kind))
        docs.add(f"{set_id}-{number}", text, details)
    return docs


def _is_handle(text: str, start: int) -> bool:
    """The corpus labels many "@" signs and account handles as persons."""
    return text[start] == "@" or text[:start].rstrip().endswith("@")


def _wnut() -> Docs:
    path = _need(WNUT, "download the WNUT 2017 test file")
    return _posts("posts-wnut17", path, _wnut_line, kinds.WNUT)


def _btc() -> Docs:
    path = _need(BTC, "download test part F of the Broad Twitter Corpus")
    # The corpus has "@name" as two tokens, "@" and "name"; the text gets "@name" back.
    return _posts("posts-btc", path, _btc_line, kinds.BTC, _is_handle, frozenset("@"))


def _fewnerd() -> Docs:
    path = _need(FEWNERD, "download the supervised test split of Few-NERD as parquet")
    import pyarrow.parquet

    rows = pyarrow.parquet.read_table(path, columns=["id", "tokens", "ner_tags",
                                                    "fine_ner_tags"]).to_pylist()
    docs = Docs()
    for place in _sample(len(rows), 5000):
        row = rows[place]
        tokens, before = [], 0
        for token, coarse, fine in zip(row["tokens"], row["ner_tags"], row["fine_ner_tags"]):
            name = kinds.FEWNERD_TYPES[coarse - 1] if coarse else None
            tag = "O" if name is None else ("I-" if fine == before else "B-") + name
            tokens.append((token, tag))
            before = fine if coarse else 0
        text, spans = join_tokens(tokens)
        docs.add(f"wiki-fewnerd-{row['id']}", text,
                 [Detail(a, b, docs.kind(kinds.FEWNERD, t)) for a, b, t in spans])
    return docs


# -- e-mail archives -------------------------------------------------------------


def _members(archive: zipfile.ZipFile, part: str) -> tuple[dict[str, str], list[str]]:
    """The e-mails of one part as {base name: member}, sorted by member, and its label files.

    An e-mail is <top>/<part>/<folder>/<name>, a label file <top>/<part>/<name>.labels.
    """
    names = sorted(name for name in archive.namelist() if not name.endswith("/"))
    if len({name.split("/")[0] for name in names}) > 1:
        raise ValueError(f"{archive.filename} has more than one top folder")
    emails, label_files = {}, []
    for name in names:
        path = name.split("/")[1:]
        if len(path) < 2 or path[0] != part:
            continue
        if len(path) == 3:
            if path[2] in emails:
                raise ValueError(f"{archive.filename} has {path[2]} twice in {part}")
            emails[path[2]] = name
        elif len(path) == 2 and name.endswith(".labels"):
            label_files.append(name)
    return emails, label_files


def _name_labels(archive: zipfile.ZipFile, label_files: list[str]):
    """(e-mail base name, start, length) of every line that labels a true name."""
    for member in label_files:
        for line in archive.read(member).decode("latin-1").split("\n"):
            fields = line.split()
            if len(fields) == 5 and fields[0] == "addToType" and fields[4] == "true_name":
                yield fields[1], int(fields[2]), int(fields[3])


def _trimmed(text: str, start: int, end: int) -> tuple[int, int]:
    """The span without the white space at its ends."""
    value = text[start:end]
    return start + len(value) - len(value.lstrip()), start + len(value.rstrip())


def _add_archive(docs: Docs, prefix: str, collection: str, path: Path, part: str) -> None:
    with zipfile.ZipFile(path) as archive:
        emails, label_files = _members(archive, part)
        texts = {name: archive.read(member).decode("latin-1").replace("\r", "")
                 for name, member in emails.items()}
        spans = {name: set() for name in texts}
        for name, start, length in _name_labels(archive, label_files):
            if name not in texts:
                docs.notes["labels_without_file"] += 1
                continue
            if start + length > len(texts[name]):
                raise ValueError(f"a span reaches past the end of {emails[name]} in {path}")
            first, end = _trimmed(texts[name], start, start + length)
            if first < end:
                spans[name].add((first, end))
    tags = (("collection", collection),)
    for name, text in texts.items():
        docs.add(f"{prefix}-{collection}-{name}", text,
                 [Detail(a, b, "name", tags) for a, b in sorted(spans[name])]
                 # The source does not label a name inside an address: optional, not ordinary.
                 + [Detail(*found.span(), "other") for found in _ADDRESS.finditer(text)])


def _enron(set_id: str, part: str) -> Callable[[], Docs]:
    """The loader of one part, `train` or `test`, of the two Enron archives."""
    def load_folders() -> Docs:
        paths = [_need(ENRON / file, 'download the "Minorthird format" archives of the Enron '
                       "e-mail name sets (CMU, Minkov, Wang and Cohen 2005)")
                 for _, file in ENRON_ARCHIVES]
        docs = Docs()
        docs.notes["labels_without_file"] = 0
        for (collection, _), path in zip(ENRON_ARCHIVES, paths):
            _add_archive(docs, set_id, collection, path, part)
        return docs

    return load_folders


# -- court judgments --------------------------------------------------------------

# Copied from train/legal.py: the benchmark works without the training code.
_FIFTH = 5  # a doc_id that divides by this is never trained on: the development part
_HONORIFIC = re.compile(r"^(?:(?:Mr|Mrs|Ms|Miss|Dr|Prof|Sir|Judge|Justice)(?![^\W\d_])\.?\s*)+")
_INITIALS = re.compile(r"(?:[^\W\d_]\.[ \u00a0-]*)+(?:[^\W\d_]\.?)?|[^\W\d_]\.?")
_NEEDS = {"DIRECT": "direct identifier", "QUASI": "quasi-identifier",
          "NO_MASK": "no need to mask"}


def _one_annotation(rows: list[dict]) -> list[dict]:
    """One row per document, in doc_id order: that of a quality-checked annotator when there is
    one, else that of the first annotator by id."""
    chosen: dict[str, dict] = {}
    checked = lambda row: row["annotator_id"] in row["quality_checked"]
    for row in sorted(rows, key=lambda r: (r["doc_id"], str(r["annotator_id"]))):
        before = chosen.setdefault(row["doc_id"], row)
        if checked(row) and not checked(before):
            chosen[row["doc_id"]] = row
    return list(chosen.values())


def _person(text: str, start: int, end: int, need: str) -> list[Detail]:
    """The details of a person: a leading honorific is a title, initials are optional."""
    details = []
    title = _HONORIFIC.match(text[start:end])
    if title:
        details.append(Detail(start, start + len(title.group().rstrip()), "title"))
        start += title.end()
    value = text[start:end].rstrip()
    end = start + len(value)
    if not value:
        return details
    if _INITIALS.fullmatch(value):  # an anonymised person
        return details + [Detail(start, end, "other")]
    return details + [Detail(start, end, "name", (("identifier", _NEEDS[need]),))]


def _tab(set_id: str, part: str) -> Callable[[], Docs]:
    """The loader of the Text Anonymization Benchmark: all of its `test` part, or the `dev` fifth
    of its training part."""
    def load_judgments() -> Docs:
        path, name = ((TAB_TEST, "echr_test") if part == "test" else (TAB_TRAIN, "echr_train"))
        _need(path, f"download {name}.zip of the Text Anonymization Benchmark")
        with zipfile.ZipFile(path) as archive:
            rows = json.loads(archive.read(f"{name}.json"))
        if part == "dev":
            rows = [r for r in rows if int(re.sub(r"\D", "", r["doc_id"])) % _FIFTH == 0]
        docs = Docs()
        for row in _one_annotation(rows):
            text, details = row["text"], []
            for mention in row["entity_mentions"]:
                start, end = mention["start_offset"], mention["end_offset"]
                if mention["entity_type"] == "PERSON":
                    details += _person(text, start, end, mention["identifier_type"])
                else:
                    details.append(Detail(start, end,
                                          docs.kind(kinds.TAB, mention["entity_type"])))
            docs.add(f"{set_id}-{row['doc_id']}", text, details)
        return docs

    return load_judgments


# -- generated documents --------------------------------------------------------


def _nemotron() -> Docs:
    path = _need(NEMOTRON, "download the test split of Nemotron-PII")
    import pyarrow.parquet

    file = pyarrow.parquet.ParquetFile(path)
    locales = file.read(columns=["locale"]).column("locale").to_pylist()
    us_rows = [i for i, locale in enumerate(locales) if locale == "us"]
    wanted = {us_rows[i] for i in _sample(len(us_rows), 3000)}
    docs, place = Docs(), 0
    for batch in file.iter_batches(batch_size=2000, columns=["uid", "text", "spans"]):
        for offset in range(batch.num_rows):
            if place + offset in wanted:
                _add_nemotron(docs, batch.slice(offset, 1).to_pylist()[0])
        place += batch.num_rows
    return docs


def _add_nemotron(docs: Docs, row: dict) -> None:
    spans = row["spans"]
    if isinstance(spans, str):
        spans = ast.literal_eval(spans)
    details = [Detail(s["start"], s["end"], docs.kind(kinds.NEMOTRON, s["label"]))
               for s in spans]
    docs.add(row["uid"], row["text"], details)


def occurrences(text: str, entities: list[dict]) -> tuple[list[Detail], list[str], list[str]]:
    """Details for entity strings that come without offsets.

    Every occurrence that is not inside a longer run of letters or digits counts, with the kind
    of the entity's first type; where two overlap, the longer one wins. Returns the details, the
    entity strings never found and the unknown types.
    """
    found, missing, unmapped = [], [], []
    for entity in entities:
        value = str(entity["entity"]).strip()
        label = entity["types"][0] if entity["types"] else ""
        if label not in kinds.GRETEL:
            unmapped.append(label)
        places = [m.span() for m in re.finditer(_whole(value), text)] if value else []
        if not places:
            missing.append(value)
        found += [(a, b, kinds.GRETEL.get(label, "other")) for a, b in places]
    taken, details = set(), []
    for start, end, kind in sorted(found, key=lambda f: (f[0] - f[1], f[0])):
        if not taken.intersection(range(start, end)):
            taken.update(range(start, end))
            details.append(Detail(start, end, kind))
    return sorted(details, key=lambda d: d.start), missing, unmapped


def _whole(value: str) -> str:
    """A pattern for `value` that is not inside a longer run of letters or digits."""
    before = r"(?<![^\W_])" if value[:1].isalnum() else ""
    after = r"(?![^\W_])" if value[-1:].isalnum() else ""
    return before + re.escape(value) + after


def _gretel() -> Docs:
    path = _need(GRETEL, "download the test split of Gretel PII masking (English)")
    import pyarrow.parquet

    rows = pyarrow.parquet.read_table(path, columns=["uid", "text", "entities"]).to_pylist()
    docs = Docs()
    docs.notes.update(entities=0, entities_not_found=0)
    for row in rows:
        entities = ast.literal_eval(row["entities"])
        details, missing, unmapped = occurrences(row["text"], entities)
        docs.notes["entities"] += len(entities)
        docs.notes["entities_not_found"] += len(missing)
        docs.notes["unmapped"].update(unmapped)
        docs.add(row["uid"], row["text"], details)
    return docs


def _presidio() -> Docs:
    path = _need(PRESIDIO, "download synth_dataset_v2.json from Presidio research")
    docs = Docs()
    for number, row in enumerate(json.loads(path.read_text(encoding="utf-8"))):
        docs.add(f"support-presidio-{number}", row["full_text"],
                 [Detail(s["start_position"], s["end_position"],
                         docs.kind(kinds.PRESIDIO, s["entity_type"])) for s in row["spans"]])
    return docs


# -- labelled documents from outside ---------------------------------------------


def join_pieces(text: str, pieces) -> list[tuple[int, int]]:
    """The (start, end) pieces of one entity, joined where only signs lie between them: no
    letter, no digit and no line break."""
    out: list[tuple[int, int]] = []
    for start, end in sorted(pieces):
        if out:
            first, last = out[-1]
            gap = text[last:start]
            if start <= last or (not any(c.isalnum() for c in gap)
                                 and len(f".{gap}.".splitlines()) == 1):
                out[-1] = (first, max(last, end))
                continue
        out.append((start, end))
    return out


def _redactionbench() -> Docs:
    path = _need(REDACTIONBENCH, "download the test split of RedactionBench")
    import pyarrow.parquet

    rows = pyarrow.parquet.read_table(path, columns=["document_id", "text", "entities",
                                                    "category", "is_synthetic"]).to_pylist()
    docs = Docs()
    docs.notes["signs_only"] = 0  # details with no letter or digit, which cannot be scored
    for row in rows:
        text = row["text"]
        tags = (("category", row["category"]),
                ("source", "synthetic" if row["is_synthetic"] else "real"))
        details = []
        for entity in row["entities"]:
            if entity["policy_class"] == "benign":
                continue
            kind = docs.kind(kinds.REDACTIONBENCH, entity["policy_class"])
            spans = [(s["start"], s["end"]) for s in entity["content_spans"]]
            for start, end in join_pieces(text, spans):
                if any(c.isalnum() for c in text[start:end]):
                    details.append(Detail(start, end, kind, tags))
                else:
                    docs.notes["signs_only"] += 1
        docs.add(row["document_id"], text, details)
        docs.meta[row["document_id"]] = row["category"]
    return docs


def _hyperbots() -> Docs:
    path = _need(HYPERBOTS, "download metadata.jsonl of the Hyperbots synthetic PII redaction set")
    docs = Docs()
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                row = json.loads(line)
                tags = (("doc_type", row["doc_type"]),)
                docs.add(row["id"], row["ocr_text"],
                         [Detail(p["start"], p["end"], docs.kind(kinds.HYPERBOTS, p["type"]), tags)
                          for p in row["pii"]])
    return docs


def _openpii() -> Docs:
    paths = [_need(OPENPII / f"{part}.parquet",
                   "download train.parquet and validation.parquet of ai4privacy OpenPII mini 10k")
             for part in ("train", "validation")]
    import pyarrow.parquet

    docs = Docs()
    for path in paths:
        table = pyarrow.parquet.read_table(path, columns=["uid", "source_text", "privacy_mask",
                                                          "language"])
        for row in table.to_pylist():
            if row["language"] != "en":
                continue
            mask = row["privacy_mask"]
            if isinstance(mask, str):
                mask = json.loads(mask)
            docs.add(str(row["uid"]), row["source_text"],
                     [Detail(m["start"], m["end"], docs.kind(kinds.OPENPII, m["label"]))
                      for m in mask])
    return docs


# The corpus's templates whose "bank account" is a number that names a bank, not a person.
_CANPII_BANK_CODES = ("bank_transit", "bank_routing")


def _canpii() -> Docs:
    path = _need(CANPII, "build it with .venv-bench/bin/python -m bench.make.canpii_corpus")
    docs = Docs()
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                row = json.loads(line)
                context = "context word" if row["has_context"] else "no context word"
                details = []
                for s in row["spans"]:
                    kind = docs.kind(kinds.CANPII, s["entity"])
                    if kind == "bank" and row["kind"] in _CANPII_BANK_CODES:
                        kind = "bank_code"
                    details.append(Detail(s["start"], s["end"], kind,
                                          (("sub", s["entity"]), ("context", context))))
                docs.add(row["id"], row["text"], details)
    return docs


_BUILD_PRETENDATA = "build it with python3 -m bench.make.pretendata_sets"


def _pretendata_text() -> Docs:
    paths = [_need(PRETENDATA / f"text-{pack}.ndjson", _BUILD_PRETENDATA)
             for pack in PRETENDATA_PACKS]
    docs = Docs()
    for pack, path in zip(PRETENDATA_PACKS, paths):
        lines = [line for line in path.read_text(encoding="utf-8").split("\n") if line]
        for number, line in enumerate(lines):
            row = json.loads(line)
            # The prompts come as chat messages; offsets are into the message.
            text = row["messages"][0]["content"] if "messages" in row else row["text"]
            docs.add(f"pretendata-{pack}-{number}", text,
                     [Detail(e["start"], e["end"], docs.kind(kinds.PRETENDATA, e["type"]),
                             (("column", e["type"]), ("doc_type", pack)))
                      for e in row["entities"]])
    return docs


def _pretendata_tables() -> Docs:
    path = _need(PRETENDATA / "tables.jsonl", _BUILD_PRETENDATA)
    docs = Docs()
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                row = json.loads(line)
                docs.add(row["id"], row["text"],
                         [Detail(c["start"], c["end"], docs.kind(kinds.PRETENDATA, c["column"]),
                                 (("column", c["column"]),))
                          for c in row["cells"]])
    return docs


def _formats_tags(row: dict, detail: dict) -> tuple[tuple[str, str], ...]:
    """What the set says about a detail beyond its kind, for the splits of the results."""
    tags = [(split, detail[split]) for split in ("sub", "way") if split in detail]
    if detail["kind"] == "name":
        tags.append(("names", f"{row['country']} {detail.get('source', 'other')}"))
    return tuple(tags)


def _formats(name: str) -> Callable[[], Docs]:
    def load_half() -> Docs:
        path = _need(FORMATS / f"{name}.jsonl", "build the set with bench/make")
        docs, known = Docs(), {k: k for k in KINDS}
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    row = json.loads(line)
                    docs.add(row["id"], row["text"],
                             [Detail(d["start"], d["end"], docs.kind(known, d["kind"]),
                                     _formats_tags(row, d))
                              for d in row["details"]])
        return docs

    return load_half


def _crapii() -> Docs:
    raise MissingData(f"{DATA / 'crapii'}: no loader yet; download the Cleaned Repository of "
                      "Annotated PII and write one for its format")


# -- parts of a set -------------------------------------------------------------

# RedactionBench's categories: business and legal documents, and technical material, which is
# outside the scope of the benchmark (docs/BENCHMARK.md). Every category is in one of the two.
REDACTIONBENCH_BUSINESS = ("academic", "emails", "financial", "government", "legal", "medical",
                           "operations")
REDACTIONBENCH_TECH = ("code", "files", "logs", "terminal")


def _categories(own: tuple, other: tuple) -> Callable[[str], bool]:
    """The rule of a part: documents of the categories `own`; a category of neither is an error,
    so no document is left out of both parts."""
    def picks(category: str) -> bool:
        if category not in own + other:
            raise ValueError(f"the category {category!r} is in neither part of the set")
        return category in own

    return picks


def places(set_id: str, whole: Docs) -> list[int]:
    """Where in its parent `whole` the documents of the part `set_id` are."""
    picks = SETS[set_id].picks
    return [i for i, doc in enumerate(whole) if picks(whole.meta[doc.id])]


def _part(description: str, licence: str, parent: str, set_id: str, picks, scope: str) -> "Set":
    """A set that is the documents of another set that `picks` chooses."""
    def load_part() -> Docs:
        whole, docs = load(parent), Docs()
        for place in places(set_id, whole):
            docs.append(whole[place])
        return docs

    # No set with parts labels names only.
    return Set(description, licence, False, load_part, scope, parent, picks)


# -- the list -------------------------------------------------------------------


@dataclass(frozen=True)
class Set:
    description: str
    licence: str
    names_only: bool
    loader: Callable[[], Docs]
    # Where the report gives it: in the "headline"; as "general" text of other kinds (posts,
    # Wikipedia), in a table of its own and not part of the headline mean; with the "extra" sets;
    # "outside" the scope of the benchmark; or as a "whole" that is only given through its parts.
    scope: str = "headline"
    part_of: str = ""  # the set this one is a part of
    picks: Callable[[str], bool] | None = None  # which of that set's documents it takes


SETS = {
    "posts-wnut17": Set("real posts, names (WNUT 2017 test)", "CC BY 4.0", True, _wnut,
                        "general"),
    "posts-btc": Set("real tweets, names (Broad Twitter Corpus, part F)", "CC BY 4.0", True, _btc,
                     "general"),
    "wiki-fewnerd": Set("Wikipedia sentences, names (Few-NERD test, sample)", "CC BY-SA 4.0",
                        True, _fewnerd, "general"),
    "emails-enron": Set("real business e-mails, names (Enron e-mail name sets, test folders)",
                        "public record, no licence stated; not shipped", True,
                        _enron("emails-enron", "test")),
    "emails-enron-dev": Set("real business e-mails, names, development part (Enron e-mail name "
                            "sets, training folders)",
                            "public record, no licence stated; not shipped", True,
                            _enron("emails-enron-dev", "train")),
    "court-tab": Set("real court judgments, names (Text Anonymization Benchmark, test part)",
                     "MIT", True, _tab("court-tab", "test")),
    "court-tab-dev": Set("real court judgments, names, development part (a fifth of the Text "
                         "Anonymization Benchmark's training part)", "MIT", True,
                         _tab("court-tab-dev", "dev")),
    "essays-crapii": Set("student essays (Cleaned Repository of Annotated PII)",
                         "CC BY-NC 4.0, not shipped", False, _crapii),
    "support-presidio": Set("templated customer messages (Presidio research)", "MIT", False,
                            _presidio),
    "docs-nemotron-us": Set("generated documents, US (Nemotron-PII test, sample)", "CC BY 4.0",
                            False, _nemotron),
    "docs-gretel": Set("generated documents (Gretel PII masking, test)", "Apache 2.0", False,
                       _gretel),
    "formats-us-ca": Set("US and Canadian formats, test half", "this project", False,
                         _formats("test")),
    "formats-us-ca-dev": Set("US and Canadian formats, development half", "this project", False,
                             _formats("dev")),
    "docs-redactionbench": Set("real and generated documents, labelled by hand (RedactionBench)",
                               "CC BY 4.0", False, _redactionbench, "whole"),
    "docs-redactionbench-business": _part(
        "business and legal documents of RedactionBench, labelled by hand", "CC BY 4.0",
        "docs-redactionbench", "docs-redactionbench-business",
        _categories(REDACTIONBENCH_BUSINESS, REDACTIONBENCH_TECH), "headline"),
    "tech-redactionbench": _part(
        "code, technical files, logs and terminal sessions of RedactionBench, labelled by hand",
        "CC BY 4.0", "docs-redactionbench", "tech-redactionbench",
        _categories(REDACTIONBENCH_TECH, REDACTIONBENCH_BUSINESS), "outside"),
    "forms-hyperbots": Set("generated forms and statements (Hyperbots synthetic PII redaction)",
                           "CC BY 4.0", False, _hyperbots, "extra"),
    "mixed-openpii-en": Set("generated texts, English rows (ai4privacy OpenPII mini 10k)",
                            "CC BY 4.0", False, _openpii, "extra"),
    "formats-canpii": Set("template sentences with Canadian identifiers (canpii's own corpus)",
                          "Apache 2.0", False, _canpii, "extra"),
    "mixed-pretendata": Set("generated mail, tickets, chat, notes, logs and prompts (pretendata)",
                            "MIT", False, _pretendata_text, "extra"),
    "lookalikes-pretendata": Set("generated CSV tables with look-alike columns (pretendata)",
                                 "MIT", False, _pretendata_tables, "extra"),
}


def load(set_id: str) -> Docs:
    return SETS[set_id].loader()
