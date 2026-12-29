"""The scoring rules of docs/BENCHMARK.md, on tiny hand-made documents."""
import unittest

from bench import kinds
from bench.score import Detail, Doc, merge, merge_names, ratios, score_set


def doc(text, *gold):
    """A document; gold is (part of the text, kind) pairs."""
    details = []
    for value, kind in gold:
        start = text.index(value)
        details.append(Detail(start, start + len(value), kind))
    return Doc("d", text, details)


def mark(text, value, kind=None):
    start = text.index(value)
    return start, start + len(value), kind


def one(d, *marks, **options):
    return score_set([d], [list(marks)], **options)


class Characters(unittest.TestCase):
    def test_only_letters_and_digits_count(self):
        d = doc("SSN 123-45-6789.", ("123-45-6789", "gov_id"))
        got = one(d, mark(d.text, "123"), mark(d.text, "45"), mark(d.text, "6789"))
        self.assertEqual((got["hidden"], got["part"], got["missed"]), (1, 0, 0))
        self.assertEqual(got["core_chars"], 9)
        self.assertEqual(got["core_chars_visible"], 0)

    def test_hidden_part_missed(self):
        d = doc("card 4111 2222 pin 9999 ip 10.0.0.1", ("4111 2222", "card"),
                ("9999", "card_code"), ("10.0.0.1", "ip"))
        got = one(d, mark(d.text, "4111 2222"), mark(d.text, "99"))
        self.assertEqual((got["core"], got["hidden"], got["part"], got["missed"]), (3, 1, 1, 1))
        self.assertEqual(got["kinds"]["card"], {"count": 1, "hidden": 1, "part": 0, "missed": 0})
        self.assertEqual(got["kinds"]["card_code"]["part"], 1)
        self.assertEqual(got["kinds"]["ip"]["missed"], 1)
        self.assertEqual(got["core_chars"], 17)
        self.assertEqual(got["core_chars_visible"], 7)
        self.assertAlmostEqual(got["recall"], 1 / 3)
        self.assertAlmostEqual(got["leak"], 7 / 17)


class Marks(unittest.TestCase):
    def test_mark_a_little_too_wide_is_right(self):
        d = doc("Mr. John Smith left", ("John Smith", "name"))
        got = one(d, mark(d.text, "Mr. John Smith"))
        self.assertEqual((got["right"], got["ignored"], got["false"]), (1, 0, 0))
        self.assertEqual(got["ordinary_chars_hidden"], 2)

    def test_mostly_ordinary_mark_touching_core_is_false(self):
        d = doc("yesterday evening Jo left", ("Jo", "name"))
        got = one(d, mark(d.text, "yesterday evening Jo"))
        self.assertEqual((got["right"], got["false"]), (0, 1))
        self.assertEqual(got["hidden"], 1)

    def test_optional_mark_is_ignored(self):
        d = doc("Ann went to Toronto", ("Ann", "name"), ("Toronto", "place"))
        without = one(d, mark(d.text, "Ann"))
        got = one(d, mark(d.text, "Ann"), mark(d.text, "Toronto"))
        self.assertEqual((got["right"], got["ignored"], got["false"]), (1, 1, 0))
        for key in ("recall", "precision", "f1", "leak", "over_marking"):
            self.assertEqual(got[key], without[key], key)

    def test_ordinary_mark_is_false_and_over_marks(self):
        d = doc("the red door", )
        got = one(d, mark(d.text, "red"))
        self.assertEqual((got["right"], got["false"]), (0, 1))
        self.assertEqual((got["ordinary_chars"], got["ordinary_chars_hidden"]), (10, 3))
        self.assertAlmostEqual(got["over_marking"], 300.0)
        self.assertEqual(got["words"], 3)
        self.assertAlmostEqual(got["false_marks_per_1000_words"], 1000 / 3)

    def test_hiding_everything_scores_badly(self):
        d = doc("please write to Ann about the very long report tomorrow", ("Ann", "name"))
        got = one(d, (0, len(d.text), None))
        self.assertEqual(got["recall"], 1.0)
        self.assertEqual(got["precision"], 0.0)
        self.assertEqual(got["f1"], 0.0)

    def test_two_marks_on_one_detail(self):
        d = doc("hi John Smith", ("John Smith", "name"))
        got = one(d, mark(d.text, "John"), mark(d.text, "Smith"))
        self.assertEqual((got["right"], got["false"], got["hidden"]), (2, 0, 1))

    def test_mark_without_counted_characters_is_no_mark(self):
        d = doc("a -- b")
        got = one(d, mark(d.text, "--"))
        self.assertEqual((got["right"], got["ignored"], got["false"]), (0, 0, 0))


class Merging(unittest.TestCase):
    def test_overlapping_and_touching_ranges_become_one(self):
        self.assertEqual(merge([(5, 8, "name"), (0, 3, "name"), (3, 5, "name")]),
                         [(0, 8, "name")])
        self.assertEqual(merge([(0, 3, "name"), (2, 5, "detail")]), [(0, 5, "detail")])
        self.assertEqual(merge([(0, 3, "name"), (3, 5, None), (6, 7, "name")]),
                         [(0, 5, None), (6, 7, "name")])
        self.assertEqual(merge([(2, 2, None)]), [])

    def test_names_separated_by_white_space_are_one_detail(self):
        text = "John  Smith, Jane"
        got = merge_names(text, [Detail(0, 4, "name"), Detail(6, 11, "name"),
                                 Detail(13, 17, "name")])
        self.assertEqual(got, [Detail(0, 11, "name"), Detail(13, 17, "name")])

    def test_names_on_different_lines_stay_apart(self):
        text = "Ann Lee\nBob Ray"
        got = merge_names(text, [Detail(0, 3, "name"), Detail(4, 7, "name"),
                                 Detail(8, 11, "name"), Detail(12, 15, "name")])
        self.assertEqual(got, [Detail(0, 7, "name"), Detail(8, 15, "name")])

    def test_only_names_are_joined_across_space(self):
        got = merge_names("12 34", [Detail(0, 2, "record_id"), Detail(3, 5, "record_id")])
        self.assertEqual(len(got), 2)

    def test_overlapping_details_of_different_kinds_are_both_kept(self):
        got = merge_names("ann@x.ca", [Detail(0, 8, "email"), Detail(0, 3, "name")])
        self.assertEqual(sorted(d.kind for d in got), ["email", "name"])


class Splits(unittest.TestCase):
    def tagged(self, text, *gold):
        """gold is (part of the text, kind, tags) triples."""
        return Doc("d", text, [Detail(text.index(v), text.index(v) + len(v), kind, tags)
                               for v, kind, tags in gold])

    def test_core_details_are_tallied_for_every_split_and_value(self):
        no = (("way", "no_label"), ("sub", "sin"))
        d = self.tagged("123 456 and 7890 and 55 in Rome",
                        ("123 456", "gov_id", no), ("7890", "gov_id", (("sub", "sin"),)),
                        ("55", "card_code", (("sub", "pin"), ("way", "no_label"))),
                        ("Rome", "place", (("sub", "city"), ("way", "sentence"))))
        got = one(d, mark(d.text, "123 456"), mark(d.text, "78"), mark(d.text, "Rome"))
        self.assertEqual(got["splits"], {
            "way": {"no_label": {"count": 2, "hidden": 1, "part": 0, "missed": 1}},
            "sub": {"sin": {"count": 2, "hidden": 1, "part": 1, "missed": 0},
                    "pin": {"count": 1, "hidden": 0, "part": 0, "missed": 1}}})

    def test_splits_add_up_over_documents(self):
        d = self.tagged("Ann", ("Ann", "name", (("names", "CA rare"),)))
        got = score_set([d, d], [[(0, 3, "name")], []])
        self.assertEqual(got["splits"], {"names": {
            "CA rare": {"count": 2, "hidden": 1, "part": 0, "missed": 1}}})

    def test_a_set_without_tags_has_no_splits(self):
        d = doc("hi Ann", ("Ann", "name"))
        self.assertEqual(one(d)["splits"], {})
        self.assertEqual(score_set([], [])["splits"], {})

    def test_merged_names_keep_the_tags_of_the_first(self):
        first, second = (("names", "US rare"),), (("names", "US common"),)
        got = merge_names("John Smith", [Detail(5, 10, "name", second),
                                         Detail(0, 4, "name", first)])
        self.assertEqual(got, [Detail(0, 10, "name", first)])


class NameOnlySets(unittest.TestCase):
    def test_a_name_that_touches_a_detail_is_still_scored(self):
        d = doc("Ann<a@b.ca>", ("Ann", "name"))
        got = one(d, (0, 3, "name"), (3, 11, "detail"), names_only=True)
        self.assertEqual((got["hidden"], got["right"], got["false"]), (1, 1, 0))
        self.assertEqual(got["names"], {"found": 1, "missed": 0, "false": 0})

    def test_detail_ranges_are_dropped(self):
        d = doc("Ann code 555", ("Ann", "name"))
        got = one(d, mark(d.text, "Ann", "name"), mark(d.text, "555", "detail"), names_only=True)
        self.assertEqual((got["right"], got["false"]), (1, 0))
        self.assertEqual(got["ordinary_chars_hidden"], 0)

    def test_web_handles_tags_emails_and_digits_are_optional_without_kinds(self):
        values = ["http://t.co/ab1", "www.site.org", "@bob_1", "#tag", "a.b@mail.com", "1234567"]
        d = doc(" , ".join(values) + " , 1234 word")
        got = one(d, *[mark(d.text, v) for v in values], mark(d.text, "word"),
                  (d.text.index("1234 word"), d.text.index("1234 word") + 4, None), names_only=True)
        self.assertEqual(got["ignored"], len(values))
        self.assertEqual(got["false"], 2)
        self.assertEqual(got["ordinary_chars_hidden"], 8)

    def test_patterns_do_not_help_a_tool_that_gives_kinds(self):
        d = doc("see @bob")
        got = one(d, mark(d.text, "@bob", "name"), names_only=True)
        self.assertEqual(got["false"], 1)

    def test_exact_match_trims_spaces_and_punctuation(self):
        d = doc("'John Smith', and Bob Ray, Eve", ("'John Smith',", "name"), ("Bob Ray", "name"),
                ("Eve", "name"))
        got = one(d, mark(d.text, "John Smith", "name"), mark(d.text, "Bob", "name"),
                  mark(d.text, " Eve", "name"), names_only=True)
        self.assertEqual(got["names"], {"found": 2, "missed": 1, "false": 1})
        self.assertAlmostEqual(got["name_precision"], 2 / 3)
        self.assertAlmostEqual(got["name_recall"], 2 / 3)
        self.assertAlmostEqual(got["name_f1"], 2 / 3)


class Empty(unittest.TestCase):
    def test_no_division_by_zero(self):
        for documents, predictions in (
            ([doc("hi Ann", ("Ann", "name"))], [[]]),
            ([doc("hi there")], [[(0, 2, None)]]),
            ([doc("")], [[]]),
            ([], []),
        ):
            got = score_set(documents, predictions, names_only=True)
            for key in ("recall", "precision", "f1", "leak", "over_marking",
                        "false_marks_per_1000_words", "name_f1"):
                self.assertIsInstance(got[key], float)

    def test_counts_give_the_same_ratios_again(self):
        d = doc("hi Ann", ("Ann", "name"))
        got = one(d, mark(d.text, "Ann"))
        self.assertEqual(ratios(got)["f1"], 1.0)

    def test_predictions_must_match_the_documents(self):
        with self.assertRaises(ValueError):
            score_set([doc("hi")], [])
        with self.assertRaises(ValueError):
            score_set([doc("hi")], [[(0, 3, None)]])


class Lookalikes(unittest.TestCase):
    """Ordinary cells that are only counted: how many were marked, per column."""

    def setUp(self):
        self.doc = doc("ref 111 222 Ann")
        self.doc.details = [Detail(4, 7, "lookalike", (("column", "order"),)),
                            Detail(8, 11, "lookalike", (("column", "order"),)),
                            Detail(12, 15, "name", (("column", "first"),))]

    def test_marked_cells_are_counted_by_column(self):
        got = score_set([self.doc], [[(5, 6, None), (12, 15, None)]])
        self.assertEqual(got["lookalikes"], {"order": {"count": 2, "marked": 1}})
        self.assertEqual((got["core"], got["hidden"]), (1, 1))
        self.assertEqual(got["splits"], {"column": {"first": {"count": 1, "hidden": 1,
                                                            "part": 0, "missed": 0}}})

    def test_a_marked_cell_is_a_false_mark_like_any_ordinary_text(self):
        got = score_set([self.doc], [[(4, 7, None)]])
        self.assertEqual((got["right"], got["ignored"], got["false"]), (0, 0, 1))
        self.assertEqual(got["ordinary_chars"], 9)
        self.assertEqual(got["ordinary_chars_hidden"], 3)

    def test_a_set_without_them_counts_none(self):
        self.assertEqual(score_set([doc("hi")], [[]])["lookalikes"], {})


class Kinds(unittest.TestCase):
    def test_every_mapped_kind_exists(self):
        self.assertEqual(set(kinds.KINDS.values()), {"core", "optional", "ordinary"})
        for labels in kinds.MAPS.values():
            self.assertLessEqual(set(labels.values()), set(kinds.KINDS))

    def test_nemotron_has_its_55_labels(self):
        self.assertEqual(len(kinds.NEMOTRON), 55)


if __name__ == "__main__":
    unittest.main()
