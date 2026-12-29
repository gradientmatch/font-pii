"""train.learn scores the development sets from token arrays; that must give what names.py gives."""
import unittest

from pii_font import names

# One capital letter, a dot, a word: what the step for initials looks at, in every position.
LINES = (
    "cc: J. K. Zorbek",
    "J. K. Zorbek signed, and J.K. Ann too.",
    "J. Ann and J. Zorbek",
    "The U. S. Embassy, U.S. Zorbek, the P.O. Zorbek and at 5 P. M. Zorbek",
    "J. K. Ann, U. S. Ann",
    # A character outside the font ends the segment: the initial behind it is the first token.
    "Ref J.\tK. Zorbek",
    "Ref J. K.\tZorbek",
    "U.\tS. Zorbek",
    "J.\tJ. K. Zorbek",
    "J. K. Zorbek\tS. Zorbek",
    # So does the end of a line, and of a document.
    "see J.",
    "K. Zorbek",
    "J. K.",
    "Zorbek",
    "B. K. citizen, J. K. Citizen",
)


class Initials(unittest.TestCase):
    def setUp(self):
        try:
            import numpy as np
            from train import data, learn
        except ImportError as error:
            self.skipTest(str(error))
        self.np, self.data, self.learn = np, data, learn
        # Classes: 0 unknown, 1 name, 2 cue word, 3 other.
        self.model = names.Model({"words": ["", " ann", "", " citizen embassy"], "endings": {},
                                  "init": [0, 0b01110, 0, 0], "rules": []})

    def scored(self, texts):
        """The names train.learn would count in these documents."""
        np, data, learn = self.np, self.data, self.learn
        vocab = {}
        corpus = data.Corpus(vocab)
        for number, text in enumerate(texts):
            corpus.add(number, data._tokens_of((text, [], None)))
        arrays = corpus.arrays()
        words = list(vocab)
        k = np.array([self.model.word_class(words[w]) if w >= 0 else -w - 1 for w in arrays["word"]], np.uint8)
        s = arrays["shape"].astype(np.uint8)
        f = np.array([self.model.init[c] >> sh & 1 if w >= 0 else 0 for c, sh, w in zip(k, s, arrays["word"])], np.uint8)
        block, where = learn.padded(arrays, k, s, f, np.zeros_like(f))
        flags = learn.with_initials(self.model, arrays, block, where, block[2][where], texts)
        return learn.spans_from_flags(arrays, flags, texts)

    def test_as_name_spans(self):
        documents = [*LINES, "\n".join(LINES)]
        expected = [[(offset + a, offset + b) for offset, line in self.data.lines(text)
                     for a, b in self.model.name_spans(line, self.data.taken_spans(line))] for text in documents]
        for text, want, got in zip(documents, expected, self.scored(documents)):
            self.assertEqual([text[a:b] for a, b in got], [text[a:b] for a, b in want], repr(text))

    def test_the_cases_are_not_empty(self):
        got = {t: [t[a:b] for a, b in spans] for t, spans in zip(LINES, self.scored(list(LINES)))}
        self.assertEqual(got["cc: J. K. Zorbek"], ["J. K. Zorbek"])
        self.assertEqual(got["The U. S. Embassy, U.S. Zorbek, the P.O. Zorbek and at 5 P. M. Zorbek"], [])
        self.assertEqual(got["Ref J.\tK. Zorbek"], [])


if __name__ == "__main__":
    unittest.main()
