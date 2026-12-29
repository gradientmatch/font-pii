"""RedactionBench's R-Score from saved predictions, on small made-up data."""
import json
import tempfile
import unittest
from pathlib import Path

from bench import rscore, run
from bench.score import Doc

README = """# A set

### Leaderboard (3 models)

Mean score.

| Rank | Model | Family | R-Score (mean) |
|---:|---|---|---:|
| 1 | Alpha | Agent | 0.800 |
| 2 | [Beta 7B](https://example.org/beta) | Span-level | 0.500 |
| 3 | [Gamma †](https://example.org/g) | Token-level | 0.400 |

† A note.

## Details

| not | part | of | it |
"""

DOCS = [Doc("a", "x \U0001f600 Ann", []), Doc("b", "none", [])]


def saved(texts):
    return {"texts_sha256": run.digest(texts),
            "ranges": [[[4, 7, "name"], [2, 2, "detail"], [3, 1, None]], []]}


class Predictions(unittest.TestCase):
    def test_one_line_per_document_without_empty_ranges(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "p.ndjson"
            rscore.write_predictions(path, DOCS, saved(d.text for d in DOCS))
            lines = [json.loads(line) for line in path.read_text().splitlines()]
        self.assertEqual(lines, [
            {"document_id": "a", "predictions": [{"start": 4, "end": 7}]},
            {"document_id": "b", "predictions": []}])

    def test_predictions_of_other_texts_are_an_error(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "p.ndjson"
            with self.assertRaisesRegex(ValueError, "predict again"):
                rscore.write_predictions(path, DOCS, saved(["other", "texts"]))
            self.assertFalse(path.exists())


class Leaderboard(unittest.TestCase):
    def test_links_and_marks_become_plain_names(self):
        self.assertEqual(rscore.leaderboard(README), [
            (1, "Alpha", "Agent", 0.8), (2, "Beta 7B", "Span-level", 0.5),
            (3, "Gamma", "Token-level", 0.4)])

    def test_a_table_that_cannot_be_read_is_an_error(self):
        for text in ("# nothing", "### Leaderboard\n\ntext only\n",
                     README.replace("| 0.500 |", "| n/a |"), README.replace("R-Score", "Score")):
            with self.assertRaisesRegex(ValueError, "leaderboard"):
                rscore.leaderboard(text)


class Merge(unittest.TestCase):
    def test_our_rows_take_their_place_by_score_and_follow_equal_ones(self):
        board = rscore.leaderboard(README)
        rows = rscore.merged(board, [("low", "Font", 0.1), ("same", "Font", 0.5),
                                     ("top", "Font", 0.9)])
        self.assertEqual([(place, name, here) for place, name, _, _, here in rows], [
            (1, "top", True), (1, "Alpha", False), (2, "Beta 7B", False), (2, "same", True),
            (3, "Gamma", False), (4, "low", True)])

    def test_place(self):
        board = rscore.leaderboard(README)
        self.assertEqual([rscore.place(board, s) for s in (0.9, 0.5, 0.45, 0.1)], [1, 2, 3, 4])


class Scope(unittest.TestCase):
    OUTPUT = {"mean_rscore": 0.5, "score_version": "v", "documents": 3, "invalid_documents": 0,
              "per_category": {"legal": 0.8, "logs": 0.2},
              "document_scores": [{"document_id": "a", "rscore": 0.9},
                                  {"document_id": "b", "rscore": 0.7},
                                  {"document_id": "c", "rscore": 0.2}]}
    CATEGORIES = {"a": "legal", "b": "legal", "c": "logs"}

    def test_categories_are_read_from_the_metadata(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "d.ndjson"
            path.write_text("".join(json.dumps(
                {"document_id": i, "text": "x", "source_metadata": {"category": c}}) + "\n"
                for i, c in self.CATEGORIES.items()), encoding="utf-8")
            self.assertEqual(rscore.categories(path), self.CATEGORIES)

    def test_means_over_the_documents_of_each_part(self):
        means = rscore.part_means(self.OUTPUT, self.CATEGORIES)
        self.assertAlmostEqual(means["business"], 0.8)
        self.assertAlmostEqual(means["technical"], 0.2)

    def test_the_page_gives_both_figures_and_no_place_for_the_business_one(self):
        results = {"pii-font": {**self.OUTPUT, "business": 0.8, "technical": 0.2}}
        text = rscore.page(rscore.leaderboard(README), results, self.CATEGORIES)
        short = text.split("## In short")[1].split("## Limits")[0]
        first, second = [line for line in short.splitlines() if line.startswith("- ")]
        self.assertIn("On the 2 business documents", first)
        self.assertIn("R-Score of 0.800: place 1 of 1", first)
        self.assertIn("no place", first)
        self.assertIn("include the 1 technical ones that are outside the font's scope", second)
        self.assertIn("R-Score is 0.500: it would take place 2 among the 3 models", second)
        self.assertIn("(by 0.30 to 0.30; the font by 0.30)", text)
        self.assertIn("| detector | R-Score | business (2) | technical (1) | legal | logs |", text)
        self.assertIn("| pii-font | 0.500 | 0.800 | 0.200 | 0.80 | 0.20 |", text)


class Business(unittest.TestCase):
    CATEGORIES = {"a": "legal", "b": "logs"}

    def results(self, **figures):
        """{detector: results} from {detector: (all, business)}."""
        return {name.replace("_", "-").replace("AT", "@"): {
                    "mean_rscore": every, "business": business, "technical": 0.1,
                    "score_version": "v", "documents": 2, "invalid_documents": 0,
                    "per_category": {"legal": business, "logs": 0.1}}
                for name, (every, business) in figures.items()}

    def test_the_tool_of_a_row(self):
        self.assertEqual(
            [rscore.tool(d) for d in (
                "pii-font", "pii-font-reference", "pii-font@80", "cloaked-sans-pii@80",
                "presidio-core", "presidio-canpii", "presidio-canpii-core",
                "gliner-pii-small-core", "gliner-nvidia")],
            ["pii-font", "pii-font", "pii-font", "cloaked-sans-pii", "presidio", "presidio",
             "presidio", "gliner-pii-small", "gliner-nvidia"])

    def test_each_tool_counts_once_by_its_best_row(self):
        results = self.results(pii_font=(0.4, 0.5), pii_font_reference=(0.4, 0.5),
                               gliner_nvidia=(0.3, 0.45), gliner_nvidia_core=(0.4, 0.6),
                               presidio=(0.2, 0.3), presidio_canpii_core=(0.2, 0.35),
                               gliner_pii_small=(0.2, 0.55))
        where, tools = rscore.tool_place(results)
        self.assertEqual(where, 3)
        self.assertEqual(tools, [("gliner-nvidia", 0.6), ("gliner-pii-small", 0.55),
                                 ("pii-font", 0.5), ("presidio", 0.35)])

    def test_the_font_counts_by_the_row_as_drawn(self):
        results = self.results(pii_font=(0.4, 0.5), pii_fontAT80=(0.4, 0.7))
        self.assertEqual(rscore.tool_place(results), (1, [("pii-font", 0.5)]))

    def test_the_table_is_ordered_by_the_business_figure_with_shared_places(self):
        results = self.results(presidio=(0.2, 0.3), pii_font=(0.4, 0.5),
                               pii_font_reference=(0.4, 0.5), gliner_nvidia=(0.35, 0.6))
        text = rscore.page(rscore.leaderboard(README), results, self.CATEGORIES)
        part = text.split("## Business documents only")[1].split("## Our runs")[0]
        rows = [line for line in part.splitlines() if line.startswith("| ")][2:]
        self.assertEqual(rows, [
            "| 1 | gliner-nvidia | Span-level | 0.600 | 0.350 | 0.100 |",
            "| 2 | pii-font | Font | 0.500 | 0.400 | 0.100 |",
            "| 2 | pii-font-reference | Library | 0.500 | 0.400 | 0.100 |",
            "| 4 | presidio | Library | 0.300 | 0.200 | 0.100 |"])

    def test_the_limit_is_left_out_when_a_row_is_not_higher_on_business(self):
        results = self.results(pii_font=(0.4, 0.5), presidio=(0.3, 0.2))
        self.assertEqual(rscore._higher_on_business(results), [])


BOARD = [(1, "Agent A", "General-purpose agent", 0.9), (2, "Agent B", "General-purpose agent", 0.8),
         (3, "Perplexity PII-Tracer", "Token-level", 0.6), (4, "CobuildX 17M", "Token-level", 0.5),
         (5, "Agent C", "General-purpose agent", 0.45),
         (6, "Gretel GLiNER bi-large", "Span-level", 0.4),
         (7, "NVIDIA GLiNER PII", "Span-level", 0.3)]


class Published(unittest.TestCase):
    def results(self):
        return Business().results(pii_font=(0.4, 0.5), tracer=(0.55, 0.65),
                                  tracer_core=(0.7, 0.8), cobuildx_17m=(0.52, 0.55),
                                  gliner_gretel=(0.4, 0.45), gliner_nvidia=(0.25, 0.3))

    def test_the_tools_of_the_new_rows(self):
        self.assertEqual(
            [rscore.tool(d) for d in ("tracer-core", "cobuildx-17m-core", "cobuildx-32m",
                                      "privacy-filter-core", "gliner2-fastino-core",
                                      "gliner-gretel-core")],
            ["tracer", "cobuildx-17m", "cobuildx-32m", "privacy-filter", "gliner2-fastino",
             "gliner-gretel"])
        self.assertEqual([rscore._type(d) for d in ("tracer", "cobuildx-68m", "privacy-filter",
                                                    "gliner2-fastino", "gliner-gretel")],
                         ["Token-level"] * 3 + ["Span-level"] * 2)

    def test_runs_of_places(self):
        self.assertEqual(rscore._ranges([11, 1, 2, 3, 4, 5]), "1 to 5 and 11")
        self.assertEqual(rscore._ranges([3]), "3")

    def test_the_detector_models_and_what_was_not_run(self):
        including, not_run = rscore.detector_models(BOARD, self.results())
        self.assertEqual(including,
                         ", including the three detector models placed 3 to 4 and 6 on the "
                         "leaderboard")
        self.assertEqual(not_run, " Of the leaderboard's models down to place 6, those not run "
                                  "are the general-purpose language-model agents (places 1 to 2 "
                                  "and 5), which cannot be run here.")
        self.assertEqual(rscore.detector_models(BOARD, {"pii-font": {}}), ("", ""))

    def test_the_table_gives_the_row_with_all_labels_by_published_place(self):
        rows = [line for line in rscore._published_table(BOARD, self.results()).splitlines()
                if line.startswith("| ")][2:]
        self.assertEqual(rows, [
            "| Perplexity PII-Tracer | tracer | 0.550 | 0.600 | -0.050 |",
            "| CobuildX 17M | cobuildx-17m | 0.520 | 0.500 | +0.020 |",
            "| Gretel GLiNER bi-large | gliner-gretel | 0.400 | 0.400 | +0.000 |",
            "| NVIDIA GLiNER PII | gliner-nvidia | 0.250 | 0.300 | -0.050 |"])

    def test_the_page_has_the_table_and_names_the_models(self):
        text = rscore.page(BOARD, self.results(), Business.CATEGORIES)
        short = text.split("## In short")[1].split("## Limits")[0]
        self.assertIn("including the three detector models", short)
        self.assertIn("Perplexity's PII-Tracer 0.800", short)
        part = text.split("## Run here and as published")[1].split("## What was run")[0]
        self.assertIn("not the leaderboard's tuned runs", part)

    def test_no_table_without_a_shared_model(self):
        text = rscore.page(rscore.leaderboard(README),
                           Business().results(pii_font=(0.4, 0.5)), Business.CATEGORIES)
        self.assertNotIn("Run here and as published", text)


class Why(unittest.TestCase):
    def test_the_sentence_needs_both_rows(self):
        board = [(1, "Gretel GLiNER bi-large", "Span-level", 0.427)]
        results = Business().results(gliner_gretel=(0.361, 0.4), gliner_pii_small=(0.274, 0.3))
        self.assertIn("scores 0.066 lower", rscore._why_they_differ(board, results)[0])
        del results["gliner-pii-small"]
        self.assertEqual(rscore._why_they_differ(board, results), [])


class Limits(unittest.TestCase):
    def test_a_pair_that_was_not_run_is_said_to_be_missing(self):
        text = rscore._pairs(["gliner-pii-small"])
        self.assertIn('our `gliner-nvidia*` rows (not run yet) and "NVIDIA GLiNER PII"', text)
        self.assertIn('our `gliner-pii-small*` rows and "Knowledgator GLiNER PII"', text)


if __name__ == "__main__":
    unittest.main()
