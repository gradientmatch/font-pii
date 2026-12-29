"""Every word of the model's word list: the built font must mark what names.py marks.

The word list is one rule per word, and how those rules are grouped into subtables is free. This
goes through all of them twice: in the marks on lines that hold the word, and in the rules of the
built font. A lost rule does not always change a mark, so only the second sees every word.
"""
import tempfile
import unittest
from pathlib import Path

from fontTools.ttLib import TTFont

from pii_font import build, name_rules, names
from test_font import expected_mask
from test_names_font import mismatches

_tmp = None
PATHS = {}
MODEL = None


def setUpModule():
    global _tmp, MODEL
    _tmp = tempfile.TemporaryDirectory()
    PATHS.update(build.build(Path(_tmp.name) / "a"))
    MODEL = names.Model.load()


def tearDownModule():
    _tmp.cleanup()


def word_lines(word):
    """The word alone, capitalised, where a name is likely, and in capitals behind a title."""
    capital = word[:1].upper() + word[1:]
    return [word, capital, f"Dear {capital} {capital},", f"Mr. {word.upper()}"]


class WordListTest(unittest.TestCase):
    def test_every_listed_word(self):
        lines = [line for word in sorted(MODEL.classes) for line in word_lines(word)]
        want = [expected_mask(line, MODEL) for line in lines]
        marked = sum("X" in w for w in want)
        bad = mismatches(lines, want, PATHS["ttf"], "ot")
        print(f"\nword list: {len(MODEL.classes)} words, {len(lines)} lines, {marked} with a "
              f"match, {len(bad)} mismatches")
        self.assertGreater(len(MODEL.classes), 10_000)
        self.assertEqual(len(bad), 0, "shortest mismatches (text, model, font):\n"
                         + "\n".join(map(repr, bad[:10])))


def chain_subtables(lookup):
    """The format 2 chain context subtables of a lookup, or None if it holds anything else."""
    found = []
    for subtable in lookup.SubTable:
        kind = lookup.LookupType
        if kind == 7:
            kind, subtable = subtable.ExtensionLookupType, subtable.ExtSubTable
        if kind != 6 or subtable.Format != 2:
            return None
        found.append(subtable)
    return found


def rule_sets(subtable):
    """(first input class, its rules) for every set of the subtable that holds any."""
    return [(first, found.ChainSubClassRule)
            for first, found in enumerate(subtable.ChainSubClassSet)
            if found is not None and found.ChainSubClassRule]


def count_rules(subtables):
    return sum(len(rules) for subtable in subtables for _, rules in rule_sets(subtable))


class WordRulesTest(unittest.TestCase):
    """The word list lookup itself: one rule for every listed word, and every rule reachable."""

    @classmethod
    def setUpClass(cls):
        font = TTFont(PATHS["ttf"])
        chains = [chain_subtables(lookup) for lookup in font["GSUB"].table.LookupList.Lookup]
        cls.subtables = max((c for c in chains if c), key=count_rules)
        # The word of every rule the font must have, numbered as name_rules._word_list does.
        folded = sorted(name_rules.Alphabet(font.getBestCmap()).fold)
        number = {letter: i for i, letter in enumerate(folded)}
        carrier = 1 + 2 * len(folded)
        cls.words = {}
        for word in MODEL.classes:
            if word and all(letter in number for letter in word) and len(word) < 60:
                later = tuple(1 + len(folded) + number[x] for x in word[1:])
                cls.words[1 + number[word[0]], (*later, carrier)] = word
        cls.rules = [((first, tuple(rule.Input)), rule) for subtable in cls.subtables
                     for first, rules in rule_sets(subtable) for rule in rules]

    def test_one_rule_for_every_word(self):
        keys = [key for key, _ in self.rules]
        found = set(keys)
        missing = sorted(self.words[key] for key in self.words.keys() - found)
        unknown = sorted(found - self.words.keys())
        print(f"\nword rules: {len(keys)} rules in {len(self.subtables)} subtables, "
              f"{len(self.words)} words expected, {len(missing)} missing, "
              f"{len(unknown)} unknown, {len(keys) - len(found)} twice")
        self.assertGreater(len(self.words), 10_000)
        self.assertEqual(missing[:10], [], f"{len(missing)} words have no rule")
        self.assertEqual(unknown[:10], [], f"{len(unknown)} rules are for no listed word")
        self.assertEqual(len(keys), len(found), "a rule stands twice")

    def test_every_rule_calls_the_lookup_of_its_class(self):
        calls = {}  # model class -> lookups its words call
        for key, rule in self.rules:
            self.assertEqual((rule.BacktrackGlyphCount, rule.LookAheadGlyphCount,
                              len(rule.SubstLookupRecord)), (0, 0, 1), key)
            word = self.words.get(key)
            if word is None:
                continue  # reported by test_one_rule_for_every_word
            record = rule.SubstLookupRecord[0]
            self.assertEqual(record.SequenceIndex, len(word), word)
            calls.setdefault(MODEL.classes[word], set()).add(record.LookupListIndex)
        print(f"\nword rules: {len(calls)} word classes")
        self.assertEqual({k: v for k, v in calls.items() if len(v) != 1}, {},
                         "words of one class call different lookups")
        lookups = [index for found in calls.values() for index in found]
        self.assertEqual(len(lookups), len(set(lookups)), "two classes share a lookup")

    def test_every_set_can_be_reached(self):
        sets = 0
        for at, subtable in enumerate(self.subtables):
            classes = subtable.InputClassDef.classDefs
            covered = {classes.get(glyph, 0) for glyph in subtable.Coverage.glyphs}
            firsts = {first for first, _ in rule_sets(subtable)}
            sets += len(firsts)
            self.assertEqual(sorted(firsts - covered), [], f"subtable {at}")
        print(f"\nword rules: {sets} sets")

    def test_no_set_is_larger_than_a_group(self):
        largest = max(len(rules) for subtable in self.subtables
                      for _, rules in rule_sets(subtable))
        print(f"\nword rules: largest set {largest}")
        self.assertLessEqual(largest, name_rules._GROUP)


if __name__ == "__main__":
    unittest.main()
