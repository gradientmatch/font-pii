"""Builds the word list, endings and context rules and writes the model file.

    PYTHONPATH=src:. .venv/bin/python -m train.learn                 # the shipped model
    PYTHONPATH=src:. .venv/bin/python -m train.learn --docs 10000 --name small --no-ship

By default it adds the made-up text of train/augment.py and the data sets of train/sources.py
and the legal and business text,
and learns 1,050 rules, then 24 with the made-up block lines, then 52 with the contract lines that
know their document (the settings below). Everything it writes besides the model is in build/names/runs/<name>/.

With --email-rules above 0, a fourth step keeps the rules of the model so far and learns so many
more on the third step's corpus with the lines of real business e-mail (train/emails.py): --emails
copies of them as they are and --emails-swapped copies with drawn names and directory codes. It follows the third step
(its folder is runs/<name>-emails/), or, with --start FILE, the rules of that model file, and then
the first three steps are not run.
"""
import argparse
import json
import subprocess
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

from pii_font import names
from train import augment, contracts, data, emails, wordlist
from train.scoring import HEADER, row, score

SOURCE = data.ROOT / "train" / "learner.cpp"
# What ships, chosen on the development sets (docs/NAMES-RESULTS.md). Limits.rules is the ceiling.
REPLACED = 15  # percent of training documents added again with other names
EVERYDAY = 60  # thousand everyday lines
RULES = 1000
WNUT = 2  # times the WNUT17 training posts are added
GRETEL = 35  # thousand Gretel documents
# Added in round 4 and left out with NAMES_ORACLE=round3.
BTC = 2  # times the Broad Twitter Corpus training tweets are added
MULTICONER = 16  # thousand MultiCoNER sentences
TEMPLATES4 = 0  # 1: the round 4 templates too
STATCAN = 0  # 1: Statistics Canada first names, as a word list and as drawn names
PLACE_TEMPLATES = 0  # 1: real places in the templates' {town}
LOWERCASE = 15  # percent of the everyday lines added again in lower case
LOWER_NEGATIVES = 0  # 1: lower-cased lines without names and sentences about places too
# Legal and business text (augment.add_legal), left out with NAMES_ORACLE=round3, as are the three
# settings under it, which round 3 had at 1,000, 22,000 and 1.
LEGAL = 20  # thousand lines from our legal templates
TAB = 1  # copies of the TAB training judgments
TABSWAP = 1  # copies of them with US and Canadian names in place of the labelled ones
CUAD = 30  # thousand contract lines without a person
# Contract lines that know their document (train/contracts.py), for the last step (CONTRACT_RULES).
CONTRACTS = 30  # thousand lines without a person, in place of the CUAD ones
PEOPLE = 2  # copies of the contract lines with a person, as they are
SWAPPED = 4  # copies of them with drawn names
COUNTED = 1  # 1: the contract lines count for the word list and classes, 2: all legal text does
FORMS = 20  # thousand made-up form lines (augment.add_forms), left out with NAMES_ORACLE=round3
FORMS_COUNTED = 0  # 1: the form lines count for the word list and classes
BLOCKS = 20  # thousand made-up signature and notice block lines (augment.add_blocks)
BLOCKS_COUNTED = 0  # 1: they count for the word list and classes
# With MORE_RULES, training has two steps: the model is learned without the block lines, then its
# first KEEP_RULES rules are kept and MORE_RULES more are learned with them (docs/NAMES.md).
MORE_RULES = 24
# A third step keeps the rules of those two and learns so many more with the contract lines.
CONTRACT_RULES = 52
# A fourth step keeps the rules so far and learns so many more with the e-mail lines; 0: none.
EMAIL_RULES = 0
EMAILS = 1  # copies of the e-mail lines as they are
EMAILS_SWAPPED = 2  # copies of those with a name or a code, with drawn ones
LEGAL_RULES = 1050
KEEP_RULES = LEGAL_RULES
LEGAL_WORDS = 21850  # fewer words than before, to keep the font under its size limit
# Of the made-up text, the clustering and dropout. Seeds move every measure by up to a few points, so
# this one was picked among 17 on the development parts and on lines held back from training
# (docs/NAMES-RESULTS.md, round 7).
LEGAL_SEED = 8


def compile_learner():
    binary = data.WORK / "learner"
    if not binary.exists() or binary.stat().st_mtime < SOURCE.stat().st_mtime:
        data.WORK.mkdir(parents=True, exist_ok=True)
        subprocess.run(["clang++", "-O3", "-std=c++17", str(SOURCE), "-o", str(binary)], check=True)
    return binary


def padded(arrays, k, s, f, g, w=names.WINDOW):
    """Puts w BOS and w EOS tokens around every segment. Returns also the token positions."""
    seg = arrays["seg"]
    lengths = np.diff(seg)
    total = len(k) + 2 * w * len(lengths)
    where = np.arange(len(k)) + w + 2 * w * np.repeat(np.arange(len(lengths)), lengths)
    starts = seg[:-1] + 2 * w * np.arange(len(lengths))
    out_k = np.full(total, names.EOS, np.uint8)
    for i in range(w):
        out_k[starts + i] = names.BOS
    out_s = np.full(total, names.NOT_A_WORD, np.uint8)
    out_f, out_g = np.zeros(total, np.uint8), np.zeros(total, np.uint8)
    out_k[where], out_s[where], out_f[where], out_g[where] = k, s, f, g
    return (out_k, out_s, out_f, out_g), where


def read_rules(path):
    rules = []
    for line in Path(path).read_text().splitlines():
        v = [int(x) for x in line.split("#")[0].split()]
        rules.append([v[0], v[1], v[2], [v[4 + 3 * i: 7 + 3 * i] for i in range(v[3])]])
    return rules


def write_rules(path, rules):
    """The reverse of read_rules."""
    Path(path).write_text("".join(
        " ".join(map(str, [flag, cls, shape, len(tests), *(x for test in tests for x in test)])) + "\n"
        for flag, cls, shape, tests in rules), encoding="utf-8")


def spans_from_flags(arrays, flags, texts):
    """Name spans of every document from the name flags of its tokens."""
    out = [[] for _ in texts]
    seg, doc, start, end = arrays["seg"], arrays["doc"], arrays["start"], arrays["end"]
    token_segment = np.repeat(np.arange(len(seg) - 1), np.diff(seg))
    chosen = np.flatnonzero(flags)
    if len(chosen):
        cuts = np.flatnonzero(np.diff(token_segment[chosen])) + 1
        for group in np.split(chosen, cuts):
            d = doc[group[0]]
            out[d] += names.join_names(texts[d], [(int(start[i]), int(end[i])) for i in group])
    return out


def with_initials(model: names.Model, arrays, block, where, flags, texts):
    """The fixed steps after the rules on a whole part, as Model.name_spans applies them, segment
    by segment: the surname behind a middle initial (names.Model.apply_middle), then initials in
    front of a name (names.Model.initial), with the letters of the two initials, then the surname
    in front of a comma (names.Model.apply_comma), then the three steps for e-mail headers
    (apply_directory, apply_directory_end, apply_list).
    `texts` are the documents the arrays were made from."""
    k, s = block[0][where], block[1][where]
    seg, doc, start, end = arrays["seg"], arrays["doc"], arrays["start"], arrays["end"]
    text = lambda i: texts[doc[i]][start[i]:end[i]]
    dot = names.PUNCT_BASE + names.PUNCT.index(".")
    # Only segments with a word of one capital letter can change in the first step.
    capitals = np.flatnonzero((s == names.ONE_CAPITAL) & (k < names.BOS))
    for which in np.unique(np.searchsorted(seg, capitals, side="right")):
        a, b = seg[which - 1], seg[which]
        model.apply_middle(k[a:b], s[a:b], flags[a:b])
    at = np.flatnonzero((s[:-2] == names.ONE_CAPITAL) & (k[1:-1] == dot) & (k[:-2] < names.BOS))
    which = np.searchsorted(seg, at, side="right")
    for p, a, b in reversed(list(zip(at, seg[which - 1], seg[which]))):
        if p + 2 < b:
            pair = text(p - 2) + text(p) if p - 2 >= a else ""
            model.initial(k[a:b], s[a:b], flags[a:b], p - a, pair)  # slices: flags changes in place
    commas = np.flatnonzero(k == names._COMMA)
    for which in np.unique(np.searchsorted(seg, commas, side="right")):
        a, b = seg[which - 1], seg[which]
        gap = lambda i: texts[doc[a]][end[a + i - 1]:start[a + i]]
        model.apply_comma(k[a:b], s[a:b], flags[a:b], gap)
    # Only segments that hold a "/" or a ";" can change in the steps for e-mail headers.
    marks = np.flatnonzero(np.isin(k, (names._SLASH, names._SEMI, names._AT)))
    for which in np.unique(np.searchsorted(seg, marks, side="right")):
        a, b = seg[which - 1], seg[which]
        gap = lambda i: texts[doc[a]][end[a + i - 1]:start[a + i]]
        model.apply_directory(k[a:b], s[a:b], flags[a:b])
        model.apply_directory_end(k[a:b], s[a:b], flags[a:b], gap)
        model.apply_list(k[a:b], s[a:b], flags[a:b], gap)
    return flags


class Run:
    """One training run, with the development set scored at any number of rules."""

    def __init__(self, name, limits, docs=None, min_score=3, change=None, start=None):
        """start: a model whose rules are applied first; limits.rules counts them too. Its word
        list and endings must be what this input gives, and its starting flags are used."""
        self.folder = data.WORK / "runs" / name
        self.folder.mkdir(parents=True, exist_ok=True)
        self.limits = limits
        began = time.time()
        self.corpus = data.cache(docs)
        if change:  # train.limits only: measures a different input
            self.corpus = change(self.corpus)
        self.model, states = wordlist.build(self.corpus, limits)
        more = []
        if start:
            for part in ("words", "endings"):
                assert self.model[part] == start[part], f"the start model has other {part}"
            self.model["init"] = start["init"]
            states = {part: (k, s, wordlist.init_flags(k, s, start["init"]), g)
                      for part, (k, s, _, g) in states.items()}
            write_rules(self.folder / "start.rules", start["rules"])
            more = [str(self.folder / "start.rules")]
        print(f"word list and states: {time.time() - began:.0f} s", flush=True)
        blocks, self.where = [], {}
        self.parts = self.corpus.get("parts", data.PARTS)
        for part in ("train", *self.parts):
            arrays = self.corpus[part]
            if part == "train":
                arrays = wordlist.joined(wordlist.joined(arrays, self.corpus.get("sources")),
                                         self.corpus.get("extra"))
            given = states[part]
            if part == "train" and "unlearned" in self.corpus:
                from train.limits import keep  # train.limits imports this module

                low, high = self.corpus["unlearned"]
                learned = (arrays["doc"] < low) | (arrays["doc"] >= high)
                arrays, given = keep(arrays, learned), [a[learned] for a in given]
            block, self.where[part] = padded(arrays, *given, w=max(names.WINDOW, limits.window))
            blocks.append(block)
        with open(self.folder / "states.bin", "wb") as handle:
            handle.write(np.int32(len(blocks)).tobytes())
            for block in blocks:
                handle.write(np.int32(len(block[0])).tobytes())
                for array in block:
                    handle.write(array.tobytes())
        self.blocks = blocks
        subprocess.run(
            [str(compile_learner()), str(limits.rules), str(limits.window), str(min_score),
             str(self.folder / "states.bin"), str(self.folder / "out"), *more], check=True,
        )
        self.rules = read_rules(self.folder / "out.rules")
        with open(self.folder / "model.json", "w", encoding="utf-8") as handle:
            json.dump(dict(self.model, rules=self.rules), handle, ensure_ascii=False, separators=(",", ":"))

    def dev_flags(self, rules: int) -> dict:
        """Flags of the development tokens after the first `rules` rules (a multiple of 100)."""
        rules = min(rules // 100 * 100 if rules < len(self.rules) else len(self.rules), len(self.rules))
        raw = np.fromfile(self.folder / f"out.flags{rules}", np.uint8)
        out, at = {}, 0
        model = names.Model(dict(self.model, rules=[]))
        for part, block in zip(self.parts, self.blocks[1:]):
            flags = raw[at:at + len(block[0])][self.where[part]]
            out[part] = with_initials(model, self.corpus[part], block, self.where[part], flags,
                                      data.dev_gold(part)[0])
            at += len(block[0])
        return out

    def scores(self, rules: int, parts=None) -> dict:
        parts = parts or self.parts
        flags, unseen = self.dev_flags(rules), unseen_in(self.corpus)
        out = {}
        for part in parts:
            texts, gold = data.dev_gold(part)
            out[part] = score(texts, gold, spans_from_flags(self.corpus[part], flags[part], texts), unseen)
        return out

    def size(self, rules: int):
        words = sum(len(w.split()) for w in self.model["words"])
        rules = min(rules, len(self.rules))
        return words, rules, len(self.model["endings"]), int(3.7 * words + 25 * (rules + len(self.model["endings"])))


def unseen_in(corpus):
    seen = set(corpus["vocab"][: corpus["train_vocab"]])

    def unseen(name: str) -> bool:
        words = [w for w in data._WORD.findall(name) if len(w) > 1]
        return bool(words) and not any(names.fold(w) in seen for w in words)

    return unseen


def summary(results: dict) -> str:
    """One line: F1 of each development set, the mean the settings are chosen on, false alarms."""
    chosen = [p for p in ("dev_us", *data.CASUAL_DEV) if p in results]
    cells = [f"{p} {r['f1']:.1%}" for p, r in results.items()]
    alarms = max((results[p]["false_per_1000"] for p in data.PARTS if p in results), default=0)
    mean = sum(results[p]["f1"] for p in chosen) / len(chosen)
    return f"mean {mean:.2%} | worst false/1000 on documents {alarms:.2f} | " + " | ".join(cells)


def recipe(args) -> dict:
    """The round 4 arguments of augment.add."""
    if data.ROUND3:
        return {}
    return dict(btc=args.btc, multiconer=args.multiconer * 1000, seed=args.seed, statcan=bool(args.statcan),
                places=bool(args.place_templates), templates4=bool(args.templates4),
                lowercase=args.lowercase / 100, lower_negatives=bool(args.lower_negatives))


def report(run: Run, counts):
    print(HEADER)
    lines = []
    for n in counts:
        results = run.scores(n)
        lines.append(f"{min(n, len(run.rules))} rules: {summary(results)}")
        for part, result in results.items():
            print(row(f"{min(n, len(run.rules))} rules, {part}", result))
    print("\n".join(lines))
    print("words %d, rules %d, endings %d, estimated bytes %d" % run.size(10 ** 9))


def arguments(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--docs", type=int, help="training documents (default: all)")
    parser.add_argument("--name", default="main")
    parser.add_argument("--no-ship", action="store_true", help="do not write src/pii_font/names_model.json")
    parser.add_argument("--replaced", type=int, default=REPLACED, help="percent, see train/augment.py")
    parser.add_argument("--everyday", type=int, default=EVERYDAY, help="thousand lines")
    parser.add_argument("--wnut", type=int, default=WNUT, help="copies, see train/sources.py")
    parser.add_argument("--gretel", type=int, default=GRETEL, help="thousand documents")
    parser.add_argument("--us-only", action="store_true", help="leave the international rows out")
    new = lambda value: 0 if data.ROUND3 else value
    parser.add_argument("--btc", type=int, default=new(BTC), help="copies")
    parser.add_argument("--multiconer", type=int, default=new(MULTICONER), help="thousand sentences")
    parser.add_argument("--templates4", type=int, default=new(TEMPLATES4))
    parser.add_argument("--place-templates", type=int, default=new(PLACE_TEMPLATES))
    parser.add_argument("--lowercase", type=int, default=new(LOWERCASE), help="percent")
    parser.add_argument("--lower-negatives", type=int, default=new(LOWER_NEGATIVES))
    parser.add_argument("--legal", type=int, default=new(LEGAL), help="thousand lines")
    parser.add_argument("--tab", type=int, default=new(TAB), help="copies")
    parser.add_argument("--tabswap", type=int, default=new(TABSWAP), help="copies")
    parser.add_argument("--cuad", type=int, default=new(CUAD), help="thousand lines")
    parser.add_argument("--counted", type=int, default=new(COUNTED))
    parser.add_argument("--contracts", type=int, default=new(CONTRACTS), help="thousand lines")
    parser.add_argument("--people", type=int, default=new(PEOPLE), help="copies")
    parser.add_argument("--swapped", type=int, default=new(SWAPPED), help="copies")
    parser.add_argument("--forms", type=int, default=new(FORMS), help="thousand lines")
    parser.add_argument("--forms-counted", type=int, default=new(FORMS_COUNTED))
    parser.add_argument("--blocks", type=int, default=new(BLOCKS), help="thousand lines")
    parser.add_argument("--blocks-counted", type=int, default=new(BLOCKS_COUNTED))
    parser.add_argument("--more-rules", type=int, default=new(MORE_RULES),
                        help="rules learned in a second step, with the block lines")
    parser.add_argument("--keep-rules", type=int, default=KEEP_RULES, help="of the first step")
    parser.add_argument("--first", help="the model file of the first step, if it is already trained")
    parser.add_argument("--contract-rules", type=int, default=new(CONTRACT_RULES),
                        help="rules learned in a third step, with the contract lines; with --first or 0, the "
                             "contract lines go to the steps above")
    parser.add_argument("--emails", type=int, default=new(EMAILS), help="copies")
    parser.add_argument("--emails-swapped", type=int, default=new(EMAILS_SWAPPED), help="copies")
    parser.add_argument("--email-rules", type=int, default=new(EMAIL_RULES),
                        help="rules learned in a fourth step, with the e-mail lines; 0: no fourth step")
    parser.add_argument("--start", help="a model file whose rules are all kept: only the fourth step runs")
    limits = wordlist.Limits(rules=RULES, statcan=new(STATCAN))
    if not data.ROUND3:
        limits.rules, limits.words, limits.seed = LEGAL_RULES, LEGAL_WORDS, LEGAL_SEED
    for field, default in vars(limits).items():
        parser.add_argument("--" + field.replace("_", "-"), type=type(default), default=default)
    return parser.parse_args(argv)


def guard_abbreviations(model: dict, kept: int) -> list:
    """The rules of `model` without those after the first `kept` that tag a word behind an
    abbreviation at the end of a line ("D.C. Metro", names.NOT_INITIALS): the initials step leaves
    those pairs alone, and a later rule must not take them up. Tried rule by rule, in order, on a
    word that is in no list."""
    probes = [form % (pair[0], pair[1]) for pair in names.NOT_INITIALS
              for form in ("%s.%s. Zorbek", "%s. %s. Zorbek", "%s.%s. Zorbek,")]

    def marked(rules):
        tagger = names.Model(dict(model, rules=rules))
        return {probe for probe in probes if tagger.name_spans(probe)}

    rules = model["rules"][:kept]
    before = marked(rules)
    for rule in model["rules"][kept:]:
        if not marked(rules + [rule]) - before:
            rules.append(rule)
    return rules


def train(args) -> "Run":
    limits = wordlist.Limits(**{f: getattr(args, f) for f in vars(wordlist.Limits())})

    third = bool(args.contract_rules and args.more_rules and not args.first and not args.docs)

    def changed(blocks, lines):
        """lines: with the contract lines that know their document."""
        if args.docs:  # made-up text is built from the full corpus only
            return None
        lines = lines and bool(args.contracts or args.people or args.swapped)
        # Rules added to a model keep its word list: the old contract lines go on counting for it.
        keep_words = lines and (third or args.first is not None or args.start is not None)
        cuad = 0 if lines and args.contracts and not keep_words else args.cuad

        def change(corpus):
            corpus = augment.add_legal(
                augment.add(corpus, args.replaced / 100, args.everyday * 1000, args.wnut, args.gretel * 1000,
                            args.us_only, **recipe(args)),
                args.legal * 1000, args.tab, args.tabswap, cuad * 1000, args.counted)
            corpus = augment.add_blocks(augment.add_forms(corpus, args.forms * 1000, args.forms_counted),
                                        blocks * 1000, args.blocks_counted)
            if lines:
                corpus = contracts.add(corpus, args.contracts * 1000, args.people, args.swapped,
                                       args.counted, unlearned=keep_words and bool(args.contracts))
            return corpus

        return change

    def added(name, start, rules, change):
        """`start` cut to its rules, and `rules` more."""
        return Run(name, replace(limits, rules=len(start["rules"]) + rules), args.docs, change=change, start=start)

    def written(run):
        return json.loads((run.folder / "model.json").read_text(encoding="utf-8"))

    def guarded(run, kept):
        """The run, its model file without the rules guard_abbreviations leaves out."""
        model = written(run)
        rules = guard_abbreviations(model, kept)
        print(f"rules that tag a word behind an abbreviation, left out: {len(run.rules) - len(rules)}")
        # The report that follows is the learner's, with every rule it learned.
        (run.folder / "model.json").write_text(json.dumps(dict(model, rules=rules), ensure_ascii=False,
                                                          separators=(",", ":")), encoding="utf-8")
        return run

    def three_steps():
        if not args.more_rules:
            return Run(args.name, limits, args.docs, change=changed(args.blocks, True))
        if args.first:
            first = json.loads(Path(args.first).read_text(encoding="utf-8"))
        else:
            first = written(Run(args.name + "-first", limits, args.docs, change=changed(0, not third)))
        first["rules"] = first["rules"][: args.keep_rules]
        if not third:
            return added(args.name, first, args.more_rules, changed(args.blocks, True))
        second = written(added(args.name + "-second", first, args.more_rules, changed(args.blocks, False)))
        return guarded(added(args.name, second, args.contract_rules, changed(args.blocks, True)),
                       len(second["rules"]))

    def fourth(name, start):
        """The corpus of the step before, so that the words and endings stay, and the e-mail lines."""
        before = changed(args.blocks, True)

        def change(corpus):
            return emails.add(before(corpus) if before else corpus, args.emails, args.emails_swapped)

        return guarded(added(name, start, args.email_rules, change), len(start["rules"]))

    if args.start:
        assert args.email_rules, "--start needs --email-rules"
        path = Path(args.start)
        assert path.resolve().parent != (data.WORK / "runs" / args.name).resolve(), \
            "--name would write over the start model"
        return fourth(args.name, json.loads(path.read_text(encoding="utf-8")))
    run = three_steps()
    return fourth(args.name + "-emails", written(run)) if args.email_rules else run


if __name__ == "__main__":
    args = arguments()
    run = train(args)
    report(run, [0] + [n for n in (200, 400, 600, 800, 1000, 1200, 1600) if n < len(run.rules)] + [len(run.rules)])
    if not args.no_ship:
        names.MODEL_PATH.write_text((run.folder / "model.json").read_text(encoding="utf-8"), encoding="utf-8")
        print("wrote", names.MODEL_PATH)
