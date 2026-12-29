"""The rules must also run where only what the OpenType specification allows is applied.

Microsoft Word skips a substitution that deletes a glyph, which the specification does not
allow. So the rules remove their helper glyphs by ligature, and every character must still
come out as one glyph with a cluster of its own.
"""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from fontTools.ttLib import TTFont

from pii_font import build

_SHAPERS = subprocess.run(
    ["hb-shape", "--list-shapers"], capture_output=True, text=True, check=True
).stdout.split()
SHAPERS = [s for s in ("ot", "coretext") if s in _SHAPERS]

# Made up. Between them the lines go through the structured and the label rules that make
# helper glyphs: word and number carriers, labels, values with a front marker and lists.
LINES = [
    "Leska Orvane, born March 4, 1986, lives at 1420 Maple Street, Springfield, IL 62704.",
    "D.O.B. 04/03/1986 IP 192.168.10.24 and 2001:db8::8a2e:370:7334",
    "1420 Maple Street Apt 4B, PO Box 118, A1B 2C3",
    "State: IL 62704 Passport no. XK4821937, XK4821938 and XK4821939",
    "Plate: QMR-4821, DKP-9034 or LTV-7710 VIN 1HGCM82633A004352",
    "Device ID: a7f3-99c2-41de, b8e4-00d3-52ef User name: torvane_88 Password: Qx7!mzPaL9#r",
    "employee id 44182736 memberID Tavin Merrow with the id HX4471902",
    "SIN 512 447 093, 512-44-7093 Case No. 2:21-cv-04417 phone (416) 555-0137",
]


_tmp = None
PATHS = {}


def setUpModule():
    global _tmp
    _tmp = tempfile.TemporaryDirectory()
    PATHS.update(build.build(Path(_tmp.name) / "a"))


def tearDownModule():
    _tmp.cleanup()


class WordRules(unittest.TestCase):
    def test_no_rule_deletes_a_glyph(self):
        lookups = TTFont(PATHS["ttf"])["GSUB"].table.LookupList.Lookup
        deleting = []
        for index, lookup in enumerate(lookups):
            for subtable in lookup.SubTable:
                kind = lookup.LookupType
                if kind == 7:  # extension
                    kind, subtable = subtable.ExtensionLookupType, subtable.ExtSubTable
                if kind == 2:  # multiple substitution
                    deleting += [(index, glyph) for glyph, to in subtable.mapping.items()
                                 if not to]
        self.assertEqual(deleting, [])

    def test_one_glyph_and_one_cluster_per_character(self):
        for shaper in SHAPERS:
            for line in LINES:
                with self.subTest(shaper=shaper, line=line):
                    out = subprocess.run(
                        ["hb-shape", f"--shaper={shaper}", "--output-format=json",
                         f"--text={line}", str(PATHS["ttf"])],
                        capture_output=True, encoding="utf-8", check=True).stdout
                    glyphs = json.loads(out)
                    self.assertEqual(len(glyphs), len(line))
                    self.assertEqual([g["cl"] for g in glyphs], list(range(len(line))))
                    left = [g["g"] for g in glyphs if g["g"].startswith(("dc.", "nc."))]
                    self.assertEqual(left, [])


if __name__ == "__main__":
    unittest.main()
