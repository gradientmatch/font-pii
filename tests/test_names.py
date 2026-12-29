"""Name model: tokens, spans, rule order, and agreement with the learner. Needs no data/."""
import random
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from pii_font import names
from pii_font.names import (
    A_FLAG, A_KIND, A_KIND_SHAPE, A_SHAPE, A_SHAPE_FLAG, BOS, EOS, NUMBER, PII, PUNCT, PUNCT_BASE,
    Model, fold, join_names, shape_of, tokenize,
)
from pii_font.oracle import find_spans

LEARNER = Path(__file__).resolve().parent.parent / "train" / "learner.cpp"


def tiny(words=(), endings=None, init=(0, 0, 0, 0), rules=()):
    """Classes: 0 unknown, 1 name, 2 cue word, 3 other."""
    lists = ["", "", "", ""]
    for word, cls in words:
        lists[cls] += " " + word
    masks = list(init) if any(init) else [0, 0b01110, 0, 0]  # class 1 starts as a name if capital
    return Model({"words": lists, "endings": endings or {}, "init": masks, "rules": list(rules)})


class Tokens(unittest.TestCase):
    def texts(self, line, taken=()):
        return [[(line[a:b], k) for a, b, k in segment] for segment in tokenize(line, taken)]

    def test_runs_and_punctuation(self):
        self.assertEqual(
            self.texts("O'Brien-Côté, 42 ok."),
            [[("O", -1), ("'", names._PUNCT_CODE["'"]), ("Brien", -1), ("-", names._PUNCT_CODE["-"]),
              ("Côté", -1), (",", names._PUNCT_CODE[","]), ("42", NUMBER), ("ok", -1), (".", PUNCT_BASE)]],
        )

    def test_hidden_detail_is_one_token(self):
        line = "Ann a@b.ca now"
        self.assertEqual(self.texts(line, [(4, 10)]), [[("Ann", -1), ("a@b.ca", PII), ("now", -1)]])
        # Two details that touch are one run of hidden glyphs in the font.
        self.assertEqual(self.texts("abcd", [(0, 2), (2, 4)]), [[("abcd", PII)]])
        self.assertEqual(self.texts("xab", [(1, 3)]), [[("x", -1), ("ab", PII)]])

    def test_character_outside_the_font_ends_the_segment(self):
        self.assertEqual([[t for t, _ in s] for s in self.texts("Ann\tBob 中 Cy")], [["Ann"], ["Bob"], ["Cy"]])
        self.assertEqual(self.texts(""), [])
        self.assertEqual([[t for t, _ in s] for s in self.texts("a\u00a0b")], [["a", "b"]])

    def test_skipped_characters(self):
        self.assertEqual(sorted(names.SKIPPED), sorted(" \u00a0\u00ad*_`"))
        self.assertEqual(self.texts("**Name:** `Ann_Roy`"), self.texts("Name: Ann Roy"))
        self.assertEqual([t for t, _ in self.texts("a\u00adb")[0]], ["a", "b"])

    def test_shape_and_fold(self):
        for word, shape in (("ann", 0), ("Ann", 1), ("ANN", 2), ("A", 3), ("a", 0), ("McKay", 4), ("Émile", 1), ("ÉMILE", 2)):
            self.assertEqual(shape_of(word), shape, word)
        self.assertEqual(fold("ÉMILE"), "émile")
        self.assertEqual(len(fold("İz")), 2)  # one glyph in, one glyph out


class Spans(unittest.TestCase):
    def joined(self, line, *words):
        places, at = [], 0
        for word in words:
            at = line.index(word, at)
            places.append((at, at + len(word)))
            at += len(word)
        return [line[a:b] for a, b in join_names(line, places)]

    def test_joiners(self):
        self.assertEqual(self.joined("Mary Ann Roy", "Mary", "Ann", "Roy"), ["Mary Ann Roy"])
        self.assertEqual(self.joined("Jean-Guy O'Neil", "Jean", "Guy", "O", "Neil"), ["Jean-Guy O'Neil"])
        self.assertEqual(self.joined("Ann  Roy", "Ann", "Roy"), ["Ann", "Roy"])
        self.assertEqual(self.joined("Roy, Ann", "Roy", "Ann"), ["Roy", "Ann"])
        self.assertEqual(self.joined("Ann - Roy", "Ann", "Roy"), ["Ann", "Roy"])

    def test_skipped_character_ends_a_name(self):
        for line in ("Ann_Roy", "Ann** Roy", "Ann *Roy", "Ann`s Roy", "Ann\u00adRoy"):
            self.assertEqual(self.joined(line, "Ann", "Roy"), ["Ann", "Roy"], line)
        self.assertEqual(self.joined("**Ann Roy**", "Ann", "Roy"), ["Ann Roy"])

    def test_initials(self):
        self.assertEqual(self.joined("John Q. Roy", "John", "Roy"), ["John Q. Roy"])
        self.assertEqual(self.joined("John Q Roy", "John", "Roy"), ["John Q Roy"])
        self.assertEqual(self.joined("John Q. Roy", "John", "Q", "Roy"), ["John Q. Roy"])
        self.assertEqual(self.joined("J. Roy", "J", "Roy"), ["J. Roy"])
        self.assertEqual(self.joined("John q. Roy", "John", "Roy"), ["John", "Roy"])
        self.assertEqual(self.joined("Roy. Ann", "Roy", "Ann"), ["Roy", "Ann"])


class Rules(unittest.TestCase):
    def test_start_tags_class_and_shape(self):
        model = tiny(words=[("ann", 1)])
        self.assertEqual(model.name_spans("ann Ann ANN Bob"), [(4, 11)])

    def test_longest_ending_wins(self):
        model = tiny(endings={"ski": 1, "nski": 3})
        self.assertEqual(model.word_class("Kowalski"), 1)
        self.assertEqual(model.word_class("Linski"), 3)
        self.assertEqual(model.word_class("ski"), 0)  # the word must be longer than the ending

    def test_change_is_seen_by_later_tokens_of_the_same_rule(self):
        # "not a name" becomes "name" after a name: it runs along the whole line.
        rule = [0, -1, -1, [[-1, A_FLAG, 1]]]
        model = tiny(words=[("ann", 1)], rules=[rule])
        self.assertEqual(model.name_spans("Ann one two three"), [(0, 17)])
        # Looking ahead sees the old tags, so only one word changes.
        model = tiny(words=[("ann", 1)], rules=[[0, -1, -1, [[1, A_FLAG, 1]]]])
        self.assertEqual(model.name_spans("one two Ann"), [(4, 11)])

    def test_rule_order(self):
        add = [0, 3, -1, [[-1, A_KIND, 2]]]
        remove = [1, 3, -1, []]
        words = [("dear", 2), ("sam", 3)]
        self.assertEqual(tiny(words=words, rules=[add]).name_spans("Dear Sam"), [(5, 8)])
        self.assertEqual(tiny(words=words, rules=[add, remove]).name_spans("Dear Sam"), [])
        self.assertEqual(tiny(words=words, rules=[remove, add]).name_spans("Dear Sam"), [(5, 8)])

    def test_line_edges_and_attributes(self):
        first = [0, -1, -1, [[-1, A_KIND, BOS], [1, A_KIND, EOS]]]
        self.assertEqual(tiny(rules=[first]).name_spans("Zed"), [(0, 3)])
        self.assertEqual(tiny(rules=[first]).name_spans("Zed ran"), [])
        colon = PUNCT_BASE + PUNCT.index(":")
        rule = [0, -1, 1, [[-1, A_KIND, colon], [-2, A_KIND_SHAPE, 2 * 8 + 1], [1, A_SHAPE, 5]]]
        model = tiny(words=[("name", 2)], rules=[rule])
        self.assertEqual(model.name_spans("Name: Zed."), [(6, 9)])
        self.assertEqual(model.name_spans("name: Zed."), [])

    def test_initials_in_front_of_a_name(self):
        model = tiny(words=[("ann", 1), ("citizen", 3)])
        found = lambda line: [line[a:b] for a, b in model.name_spans(line)]
        # Part of the name that follows.
        self.assertEqual(found("cc: J. K. Ann"), ["J. K. Ann"])
        self.assertEqual(found("J.K. Ann"), ["J.K. Ann"])
        # One initial joins a name but is no evidence for one.
        self.assertEqual(found("J. Ann"), ["J. Ann"])
        self.assertEqual(found("cc: J. Zorbek"), [])
        self.assertEqual(found("Plan B. Zorbek"), [])
        # Two in a row are evidence for an unknown capitalised word, and for one that starts as a name.
        self.assertEqual(found("cc: J. K. Zorbek"), ["J. K. Zorbek"])
        self.assertEqual(found("J.K. ZORBEK"), ["J.K. ZORBEK"])
        # Not for a word of a class that does not start as a name, or for a lower-case word.
        self.assertEqual(found("A. B. Citizen"), [])
        self.assertEqual(found("j. k. Zorbek"), [])
        self.assertEqual(found("J. K. zorbek"), [])
        self.assertEqual(found("J. K. ann"), [])
        # The dot is needed, and the letter must be alone and a capital.
        self.assertEqual(found("J K Zorbek"), [])
        self.assertEqual(found("Jo. K. Zorbek"), [])
        self.assertEqual(found("J. K, Zorbek"), [])
        self.assertEqual(found("J. K. 4 Zorbek"), [])
        self.assertEqual(found("J. K.\tZorbek"), [])

    def test_abbreviations_are_no_initials(self):
        model = tiny(words=[("ann", 1)])
        found = lambda line: [line[a:b] for a, b in model.name_spans(line)]
        for line in ("the U.S. Embassy", "U.S. Senate", "U.S. Army", "U.S. Marshals",
                     "U.S. Census Bureau", "the U.K. Parliament", "D.C. Metro", "B.C. Wildfire",
                     "P.O. Drawer", "P.S. Thanksgiving", "L.A. Lakers", "N.Y. Yankees",
                     "R.S.V.P. Regrets", "U.S.A. Today", "U. S. Senate"):
            with self.subTest(line=line):
                self.assertEqual(found(line), [])
        # Other letters are still evidence, also in the other order.
        for line in ("J. K. Zorbek", "J.K. ZORBEK", "R. J. Zorbek", "J.D. Zorbek", "S.U. Zorbek"):
            with self.subTest(line=line):
                self.assertEqual(found(line), [line])
        self.assertEqual(found("cc: R. J. Zorbek"), ["R. J. Zorbek"])
        # The last two letters count.
        self.assertEqual(found("J. U. S. Zorbek"), [])
        self.assertEqual(found("U. S. K. Zorbek"), ["U. S. K. Zorbek"])
        # In front of a word that is a name they are initials like any other.
        self.assertEqual(found("U.S. Ann"), ["U.S. Ann"])

    def test_no_surname_behind_at_or_slash(self):
        model = tiny(words=[("ann", 1)])
        found = lambda line: [line[a:b] for a, b in model.name_spans(line)]
        for line in ("x@Zorbek, Ann", "x@ Zorbek, Ann", "x/Zorbek, Ann", "x / Zorbek, Ann"):
            with self.subTest(line=line):
                self.assertEqual(found(line), ["Ann"])
        # At the start of a segment no token stands in front, also when an "@" ends the line.
        for line in ("Zorbek, Ann", "Zorbek, Ann @", "x@\tZorbek, Ann /"):
            with self.subTest(line=line):
                self.assertEqual(found(line), ["Zorbek", "Ann"])
        # A name for another reason stays one.
        self.assertEqual(found("x/Ann, Ann"), ["Ann", "Ann"])

    def test_nothing_crosses_a_segment(self):
        rule = [0, -1, -1, [[-1, A_SHAPE_FLAG, 1 * 2 + 1]]]
        model = tiny(words=[("ann", 1)], rules=[rule])
        self.assertEqual(model.name_spans("Ann\tbob"), [(0, 3)])
        self.assertEqual(model.name_spans("Ann bob"), [(0, 7)])


HEADER_LINES = (
    ("To: Ysolde Quellmar/NYC/Orvane@Orvane, Dana R. Lee/TOR/Halden", "Ysolde Quellmar|Dana R. Lee"),
    ("Forwarded by Kazimir Haverkamp/CHI/Halden on 03/14/2019 10:02 AM", "Kazimir Haverkamp"),
    ("cc: Marcus Whitfield/Orvane@Orvane, Chris Holland/NYC/Orvane@ORVANE",
     "Marcus Whitfield|Chris Holland"),
    ("Dana Lee/ET&S/Zorbek@ZORBEK, Mary Theresa Okonjo/Zorbek Communications@Zorbek Communications",
     "Dana Lee|Mary Theresa Okonjo"),
    ("Quellmar/NYC/Orvane@Orvane, Helen J Okonjo/NYC/Orvane", "Quellmar|Helen J Okonjo"),
    ("By /s/ Jane Parker          By /s/ Ysolde Quellmar", "Jane Parker|Ysolde Quellmar"),
    ("Assembler Option for Productname/MVS and Web/WAP services", ""),
    ("offering services in a MVNO/ESP/SP model", ""),
    ("the Seller/Buyer/Agent and/or its c/o address", ""),
    ("Trading Floor/TOR/Orvane@Orvane, Legal/NYC/Orvane", ""),
    ("Rates for Mon/Wed/Fri and Win/Mac/Linux builds", ""),
    ("To: Dana Lee/TOR/Halden@Halden, Ysolde", "Dana Lee|Ysolde"),
    ("cc: Kazimir Haverkamp/CHI/Halden, Dana R.", "Kazimir Haverkamp|Dana R"),
    ("Marcus Whitfield/NYC/Orvane@Orvane, Mary Theresa", "Marcus Whitfield|Mary Theresa"),
    ("Dana Lee/TOR/Halden@Halden, thanks", "Dana Lee"),
    # A detail behind a "/" is an address only behind a name: here the detail rules take the
    # last "Orvane@Orvane" of a line, which a line end may have cut.
    ("To: Dana Lee/TOR/Halden@Halden, Kazimir Haverkamp/Orvane@Orvane",
     "Dana Lee|Kazimir Haverkamp"),
    ("To: Kazimir Haverkamp/Orvane@Orvane, Dana Lee/TOR/Halden@Halden",
     "Kazimir Haverkamp|Dana Lee"),
    ("Kazimir Haverkamp/Orvane@Orvane", "Kazimir Haverkamp"),
    ("Kazimir Haverkamp/Orvane@OrvaneXGate", "Kazimir Haverkamp"),
    ("Kazimir Haverkamp/Orvane@Orvane, Ysolde Quellmar/Orvane@Orvane",
     "Kazimir Haverkamp|Ysolde Quellmar"),
    ("Quellmar/Orvane@Orvane", ""),
    # Never for a word on its own merit: product and version strings are no names.
    ("Chromium/118.0.0.0", ""),
    ("CriOS/124.0.0.0 Mobile/15E148", ""),
    ("Safari/537.36 Edg/122.0.0.0", ""),
    ("Zorbek/416-555-0199", ""),
    ("Dana Lee/TOR/Halden@Halden, Zorbek/dana.lee@example.com, Ysolde", "Dana Lee"),
    ("Dana Lee/TOR/Halden@Halden, Legal", "Dana Lee"),
    ("Thanks, Dana", "Dana"),
    ("To: Okonjo, Helen; Stock, Maria; Quellmar, Ysolde A.; Day, Dana",
     "Okonjo|Helen|Stock|Maria|Quellmar|Ysolde A|Day|Dana"),
    ("Cc: Haverkamp, Kazimir; Tavish, Brimley J", "Haverkamp|Kazimir|Tavish|Brimley J"),
    ("Attention: Quellmar, Ysolde; Okonjo, Helen", "Quellmar|Ysolde|Okonjo|Helen"),
    ("offices in Chicago, Illinois; Boston, Massachusetts; Gretna, Louisiana", ""),
    ("Dana Lee; Director, Sales; Zorbek Inc.", "Dana Lee"),
    ("Customer end users; Install, maintain or support Customer", ""),
    ("Sincerely, Maria", "Maria"),
    ("parties: Zorbek, Inc.; Orvane, LLC; Halden, Ltd", ""),
    ("WHEREAS, Licensor; WHEREAS, Licensee; and", ""),
    # A word with no name in front of it needs a surer address than a slash chain.
    ("Kubernetes/Docker/Linux and Python/Java/Go", ""),
    ("Excel/Word/PowerPoint or Visa/Mastercard/Amex", ""),
    ("Quellmar/NYC/Orvane", "Quellmar"),
    ("Quellmar/Legal/Orvane", ""),
    ("Quellmar/Legal/Orvane@Orvane, Dana Lee/TOR/Halden", "Quellmar|Dana Lee"),
    ("Quellmar/Orvane@Halden, Dana Lee/TOR/Halden", "Quellmar|Dana Lee"),
    ("Quellmar/Zorbek Communications@Zorbek Communications, Dana Lee/TOR/Halden",
     "Quellmar|Dana Lee"),
    ("Ysolde Quellmar/Legal/Orvane", "Ysolde Quellmar"),
    ("Y. Quellmar/Legal/Orvane", ""),
    # An unlisted given name needs a neighbour in the list.
    ("Apples, Oranges; Pears, Plums", ""),
    ("Indemnified Parties: Affiliates, Subsidiaries; Officers, Directors; Employees, Agents", ""),
    ("Products: Widgets, Gadgets; Zorbek, Orvane", ""),
    ("Section 2; Zorbek, Orvane; Halden", ""),
    ("To: Wei, Xiaoling; Stock, Maria; Quellmar, Ysolde A.; Day, Dana",
     "Wei|Xiaoling|Stock|Maria|Quellmar|Ysolde A|Day|Dana"),
    ("Cc: Okonjo, Helen; Quellmar, Ysolde; Haverkamp, Kazimir; Tavish, Brimley",
     "Okonjo|Helen|Quellmar|Ysolde|Haverkamp|Kazimir|Tavish|Brimley"),
    ("To: Quellmar, Ysolde; Haverkamp, Kazimir", ""),
    ("Cc: Okonjo, Helen J.; Quellmar, Ysolde", "Okonjo|Helen J|Quellmar|Ysolde"),
    ("Cc: Okonjo, Helen J; Quellmar, Ysolde", "Okonjo|Helen J|Quellmar|Ysolde"),
)


class Headers(unittest.TestCase):
    """The fixed steps for names in e-mail headers (docs/NAMES.md, parts 9 and 10)."""

    @unittest.skipUnless(names.MODEL_PATH.exists(), "no model file")
    def test_lines_with_the_shipped_model(self):
        model = Model.load()
        for line, expected in HEADER_LINES:
            with self.subTest(line=line):
                taken = [(a, b) for a, b, _ in find_spans(line)]
                got = [line[a:b] for a, b in model.name_spans(line, taken)]
                self.assertEqual("|".join(got), expected)

    def found(self, line):
        model = tiny(words=[("ann", 1), ("lee", 1), ("legal", 3), ("floor", 3), ("stock", 3)])
        return [line[a:b] for a, b in model.name_spans(line)]

    def test_directory_address(self):
        for line in ("Zorbek/NYC/Orvane", "Zorbek/ET&S/Orvane", "Zorbek/Halden Gas@Orvane",
                     "Zorbek/NYC@Orvane"):
            with self.subTest(line=line):
                self.assertEqual(self.found(line), ["Zorbek"])
        # No address behind it: no code, a code in lower case or of four tokens, a single letter,
        # no second "/" or "@", or a "/" or "@" in front of the word.
        for line in ("Zorbek/NYC", "Zorbek/nyc/Orvane", "Zorbek/A B C D/Orvane", "Zorbek/s/Orvane",
                     "Zorbek/N/Orvane", "x/Zorbek/NYC/Orvane", "x@Zorbek/NYC/Orvane",
                     "Zorbek/A&/Orvane"):
            with self.subTest(line=line):
                self.assertNotIn("Zorbek", self.found(line))
        # A word with no name in front of it needs a sure address: a first code token in
        # capitals, "@" behind the code, or "/", a second code and "@".
        for line in ("Zorbek/Legal@Orvane", "Zorbek/Legal/Orvane@x", "Zorbek/Halden Gas/Big Co@x",
                     "Ann Zorbek/Legal/Orvane", "Ann J. Zorbek/Legal/Orvane"):
            with self.subTest(line=line):
                self.assertIn("Zorbek", " ".join(self.found(line)))
        for line in ("Zorbek/Legal/Orvane", "Zorbek/Legal/nyc@x", "Zorbek/Legal/A B C D@x",
                     "Zorbek/Legal/Orvane/NYC@x", "J. Zorbek/Legal/Orvane"):
            with self.subTest(line=line):
                self.assertEqual(self.found(line), [])
        self.assertEqual(self.found("Lee/Legal/Orvane"), ["Lee"])  # tagged already
        # A detail behind the "/": for a tagged word, or a word with a name in front only.
        model = tiny(words=[("ann", 1), ("lee", 1), ("legal", 3)])
        for line, expected in (
            ("Lee/a@b.ca", ["Lee"]), ("Ann Zorbek/a@b.ca", ["Ann Zorbek"]),
            ("Ann J. Legal/416-555-0199", ["Ann J. Legal"]), ("Zorbek/a@b.ca", []),
            ("ZORBEK/a@b.ca", []), ("J. Zorbek/a@b.ca", []), ("Ann ZORBEK/a@b.ca", ["Ann"]),
            ("x/Ann Zorbek/a@b.ca", ["Ann Zorbek"]), ("x/Zorbek/a@b.ca", []),
        ):
            with self.subTest(line=line):
                taken = [(a, b) for a, b, _ in find_spans(line)]
                self.assertEqual([line[a:b] for a, b in model.name_spans(line, taken)], expected)
        # A known ordinary word needs a name in front of it, past one initial at most.
        self.assertEqual(self.found("Legal/NYC/Orvane"), [])
        self.assertEqual(self.found("Ann Legal/NYC/Orvane"), ["Ann Legal"])
        self.assertEqual(self.found("Ann J. Legal/NYC/Orvane"), ["Ann J. Legal"])
        self.assertEqual(self.found("Ann J. K. Legal/NYC/Orvane"), ["Ann"])
        # Two words in front of the surname, each behind one initial at most.
        self.assertEqual(self.found("Zed Bob Cy Zorbek/NYC/Orvane"), ["Bob Cy Zorbek"])
        self.assertEqual(self.found("Q. Bob R Cy Zorbek/NYC/Orvane"), ["Bob R Cy Zorbek"])
        self.assertEqual(self.found("J. Zorbek/NYC/Orvane"), ["J. Zorbek"])
        self.assertEqual(self.found("J K Zorbek/NYC/Orvane"), ["K Zorbek"])

    def test_line_end_in_a_list_of_addresses(self):
        head = "Ann Lee/NYC/Orvane, "
        for tail, expected in (
            ("Zed", ["Zed"]), ("Zed.", []), ("Zed B", ["Zed B"]), ("Zed B.", ["Zed B"]),
            ("Zed Bob", ["Zed Bob"]), ("Zed Bob C.", ["Zed Bob C"]), ("Zed B C", ["Zed B C"]),
            ("Zed Bob Cy", []), ("Zed B. Bob", []), ("zed", []), ("Legal", []), ("Zed Legal", []),
            ("Zed, ", []), (" Zed", []), ("*Zed", []),
        ):
            with self.subTest(tail=tail):
                self.assertEqual(self.found(head + tail), ["Ann Lee", *expected])
        for front in ("x/NYC, ", "x@ET&S, ", "x/Zorbek Gas, "):
            with self.subTest(front=front):
                self.assertEqual(self.found(front + "Zed")[-1:], ["Zed"])
        for front in ("NYC, ", "x/nyc, ", "x/A B C D, ", "x/a@b.ca, "):
            with self.subTest(front=front):
                line = front + "Zed"
                taken = [(a, b) for a, b, _ in find_spans(line)]
                self.assertNotIn("Zed", [line[a:b] for a, b in tiny().name_spans(line, taken)])

    def test_list_with_semicolons(self):
        for line, expected in (
            ("Stock, Ann;", ["Stock", "Ann"]), ("; Stock, Ann", ["Stock", "Ann"]),
            ("To: Stock, Ann B.; x", ["Stock", "Ann B"]), ("To; Stock, Ann B;", ["Stock", "Ann B"]),
            ("Stock, Ann; Legal, Floor", ["Stock", "Ann"]),
            ("Stock, Ann", ["Ann"]), ("To: Stock, Ann", ["Ann"]), ("x Stock, Ann;", ["Ann"]),
            ("; Stock, Ann x", ["Ann"]), ("; Stock, ann", []), ("; stock, Ann", ["Ann"]),
            ("; S, Ann", ["Ann"]), ("; Stock, Legal", []), ("; Stock,  Ann", ["Ann"]),
            ("; Stock,* Ann", ["Ann"]), ("; Stock, Ann B. C", ["Ann"]),
            # An unlisted given name alone is no evidence, neither is one next to it.
            ("Stock, Zed;", []), ("; Stock, Zed", []), ("Stock, Zed; Floor, Bob", []),
            # The item in front was a name, also with an initial, and so on along the list.
            ("; Stock, Ann; Floor, Zed", ["Stock", "Ann", "Floor", "Zed"]),
            ("; Stock, Ann B.; Floor, Zed; Legal, Bob;",
             ["Stock", "Ann B", "Floor", "Zed", "Legal", "Bob"]),
            ("; Stock, Ann B; Floor, Zed B.", ["Stock", "Ann B", "Floor", "Zed B"]),
            ("Ann; Floor, Zed", ["Ann", "Floor", "Zed"]),
            ("x; Floor, Zed", []),
            # The item behind has a sure given name.
            ("Floor, Zed; Stock, Ann", ["Floor", "Zed", "Stock", "Ann"]),
            ("To: Floor, Zed B.; Stock, Ann x", ["Floor", "Zed B", "Ann"]),
            ("Floor, Zed; Stock,  Ann", ["Ann"]), ("Floor, Zed; Stock, ann", []),
            ("x Floor, Zed; Stock, Ann", ["Stock", "Ann"]),
        ):
            with self.subTest(line=line):
                self.assertEqual(self.found(line), expected)


class Templates(unittest.TestCase):
    def test_training_templates_are_not_those_of_the_report_sets(self):
        try:
            from train.augment import check_templates
        except ImportError as error:
            self.skipTest(str(error))
        self.assertEqual(check_templates(), [])


class Sources(unittest.TestCase):
    def setUp(self):
        try:
            from train import sources
        except ImportError as error:
            self.skipTest(str(error))
        self.sources = sources

    def test_wnut_tokens_are_joined_back_into_text(self):
        tokens = [("It", "O"), ("'s", "O"), ("Ann", "B-person"), ("Roy", "I-person"), ("&gt;", "O"),
                  ("Oslo", "B-location"), (",", "O"), ("(", "O"), ("ok", "O"), (")", "O")]
        text, spans = self.sources._join(tokens)
        self.assertEqual(text, "It's Ann Roy > Oslo, (ok)")
        self.assertEqual([(text[s["start"]:s["end"]], s["label"]) for s in spans],
                         [("Ann", "first_name"), ("Roy", "last_name"), ("Oslo", "city")])

    def test_gretel_entities_are_found_in_the_text_without_titles(self):
        text = "Dr. Ann Roy met Roy."
        spans, _ = self.sources._occurrences(text, [{"entity": "Dr. Ann Roy", "types": ["name"]},
                                                    {"entity": "Roy", "types": ["last_name"]}])
        self.assertEqual([text[s["start"]:s["end"]] for s in spans], ["Ann", "Roy", "Roy"])

    def test_the_gretel_test_split_is_refused(self):
        with self.assertRaises(ValueError):
            self.sources.gretel("test")


class Shipped(unittest.TestCase):
    @unittest.skipUnless(names.MODEL_PATH.exists(), "no model file")
    def test_limits_and_hand_cases(self):
        model = Model.load()
        self.assertLessEqual(len(model.classes), 30000)
        self.assertLessEqual(len(model.init), BOS)  # a class is a K code below the edges
        self.assertLessEqual(len(model.endings), 300)
        self.assertTrue(all(2 <= len(e) <= 4 for e in model.endings))
        self.assertLessEqual(len(model.rules), 1200)
        for flag, cls, shape, tests in model.rules:
            self.assertLessEqual(len(tests), 3)
            self.assertTrue(all(0 < abs(offset) <= 3 for offset, _, _ in tests))
        for line, expected in (
            ("Dear Mr. Tremblay,", ["Tremblay"]),
            ("Patient: Mary Johnson", ["Mary Johnson"]),
            ("My name is John Smith and I live in Toronto.", ["John Smith"]),
            ("The meeting moved to May 5.", []),
            ("Please do not reply to this message.", []),
            ("- **Last Name:** Zorbek", ["Zorbek"]),
            ("Will Smith called", ["Will Smith"]),
            ("My name is Harris.", ["Harris"]),
            ("Name: Harris", ["Harris"]),
            ("My name is Zorbek.", ["Zorbek"]),
            ("tell Will I said hi", ["Will"]),
            ("Aunt Josephine is here", ["Josephine"]),
        ):
            got = [line[a:b] for a, b in names.name_spans(line, [])]
            self.assertEqual(got, expected, line)

    @unittest.skipUnless(names.MODEL_PATH.exists(), "no model file")
    def test_codes_behind_at_or_slash_are_no_surnames(self):
        model = Model.load()
        found = lambda line: [line[a:b] for a, b in model.name_spans(line)]
        for line, code, given in (
            ("Whitfield/HOU/ZQX@ZQX, Maria Lee/NA/Corp", "ZQX", "Maria Lee"),
            ("cc: Priya Venkat/NA/Corp@Zorbek, Maria", "Zorbek", "Maria"),
            ("cc: Dana Whitfield/HOU/ZQX, Maria Lee/NA/Corp", "ZQX", "Maria Lee"),
        ):
            with self.subTest(line=line):
                got = found(line)
                self.assertFalse([x for x in got if code in x], got)
                self.assertIn(given, got)
        for line in ("Zorbek, Maria", "To: Zorbek, Maria", "(Zorbek, Maria)"):
            with self.subTest(line=line):
                self.assertEqual(found(line), ["Zorbek", "Maria"])

    @unittest.skipUnless(names.MODEL_PATH.exists(), "no model file")
    def test_a_name_behind_at_or_slash_stays_a_name(self):
        model = Model.load()
        without = Model.load()
        without.apply_comma = lambda kinds, shapes, flags, gaps: flags
        for line, name in (("cc: Corp@Carter, Maria", "Carter"), ("cc: Corp/Smith, Maria", "Smith")):
            with self.subTest(line=line):
                for tagger in (without, model):  # first: a name with no help from the step
                    self.assertIn(name, [line[a:b] for a, b in tagger.name_spans(line)])


@unittest.skipUnless(shutil.which("clang++"), "needs clang++ for the learner")
class LearnerAgrees(unittest.TestCase):
    """The C++ learner and names.py must give the same tags after the same rules."""

    def test_random_lines(self):
        try:
            import numpy as np
            from train.learn import padded, read_rules
        except ImportError as error:
            self.skipTest(str(error))
        rng = random.Random(4)
        words = [("alpha", 1), ("bravo", 1), ("cue", 2), ("delta", 3), ("echo", 3)]
        base = tiny(words=words)
        vocabulary = [w for w, _ in words] + ["zulu"]

        def line():
            out = []
            for _ in range(rng.randint(1, 9)):
                word = rng.choice(vocabulary)
                out.append(rng.choice([word, word.title(), word.title(), ":", "7"]))
            return " ".join(out)

        parts, python_input = [], []
        for _ in range(2):  # training part and applied-only part
            columns, seg = ([], [], [], []), [0]
            segments = []
            for _ in range(1500):
                text = line()
                tokens = tokenize(text)[0]
                kinds, shapes, flags = base.states(text, tokens)
                # The expected answer depends on neighbours, so that there are rules to find.
                gold = [int(k < BOS and ((i > 0 and kinds[i - 1] == 2) or (i > 0 and flags[i - 1]) or
                                         (flags[i] and i + 1 < len(kinds) and kinds[i + 1] != NUMBER)))
                        for i, k in enumerate(kinds)]
                for column, values in zip(columns, (kinds, shapes, flags, gold)):
                    column += values
                seg.append(len(columns[0]))
                segments.append((kinds, shapes, flags))
            arrays = {"seg": np.array(seg)}
            block, where = padded(arrays, *(np.array(c, np.uint8) for c in columns))
            parts.append((block, where))
            python_input.append(segments)

        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            binary = folder / "learner"
            subprocess.run(["clang++", "-O1", "-std=c++17", str(LEARNER), "-o", str(binary)], check=True)
            with open(folder / "states.bin", "wb") as handle:
                handle.write(np.int32(2).tobytes())
                for block, _ in parts:
                    handle.write(np.int32(len(block[0])).tobytes())
                    for array in block:
                        handle.write(array.tobytes())
            subprocess.run([str(binary), "50", "3", "2", str(folder / "states.bin"), str(folder / "out")],
                           check=True, capture_output=True)
            rules = read_rules(folder / "out.rules")
            self.assertGreater(len(rules), 5)
            self.assertTrue(any(offset < 0 and attribute in (A_FLAG, A_SHAPE_FLAG)
                                for r in rules for offset, attribute, _ in r[3]),
                            "no rule exercises left-to-right order")
            learned = np.fromfile(folder / f"out.flags{len(rules)}", np.uint8)[parts[1][1]]
        base.rules = [(f, c, s, tuple(map(tuple, t))) for f, c, s, t in rules]
        python = [flag for kinds, shapes, flags in python_input[1] for flag in base.apply_rules(kinds, shapes, flags)]
        self.assertEqual(python, learned.tolist())


if __name__ == "__main__":
    unittest.main()
